from time import time
from src.config import config
from src.services.embedding_service import embedding_service
from src.services.qdrant_client import qdrant_service
from src.models.query import QueryRequest, QueryResponse, Citation
from qdrant_client.models import Filter, FieldCondition, MatchAny
from src.services.mongo_service import mongo_service # <-- ADD NEAR OTHER IMPORTS
import httpx
import logging
import statistics
from fastapi import HTTPException
import time
from datetime import datetime

class RagPipelineService:
    """
    Service to handle the full Retrieval-Augmented Generation (RAG) pipeline.
    """
    
    def __init__(self):
        # Initialize an asynchronous HTTP client for making API calls
        self.http_client = httpx.AsyncClient(timeout=120.0) # <-- THE FIX IS HERE
        self.llm_provider = config.LLM_PROVIDER
        
        if self.llm_provider == "deepseek":
            self.llm_api_url = f"{config.DEEPSEEK_API_BASE}/chat/completions"
            self.llm_api_key = config.DEEPSEEK_API_KEY
            if not self.llm_api_key:
                logging.error("DEEPSEEK_API_KEY is not set!")
                raise ValueError("DEEPSEEK_API_KEY is not set!")
        elif self.llm_provider == "ollama":
            self.llm_api_url = f"{config.OLLAMA_API_BASE}/api/generate" 
            self.llm_model = config.OLLAMA_MODEL
        else:
            raise ValueError(f"Unknown LLM_PROVIDER: {self.llm_provider}")

    async def query(self, request: QueryRequest) -> QueryResponse:
        """
        Execute the RAG pipeline for a given query.
        """
        start_time = time.time() # For timing the query
        try:
            # 1. Embed the user's question
            query_vector = embedding_service.embed_text([request.question])[0]
            if not query_vector:
                raise Exception("Failed to embed query.")

            # 2. Build Qdrant filter (if paper_ids are provided)
            qdrant_filter = None
            if request.paper_ids:
                qdrant_filter = Filter(
                    must=[
                        FieldCondition(
                            key="paper_id",
                            match=MatchAny(any=request.paper_ids)
                        )
                    ]
                )

            # 3. Search Qdrant for relevant chunks
            search_results = qdrant_service.client.search(
                collection_name=qdrant_service.COLLECTION_NAME,
                query_vector=query_vector,
                query_filter=qdrant_filter,
                limit=request.top_k,
                with_payload=True,
                with_vectors=False
            )
            
            if not search_results:
                return QueryResponse(answer="I couldn't find any relevant information.", citations=[], sources_used=[], confidence=0.0)

            # --- START OF NEW THRESHOLD LOGIC ---
            RELEVANCE_THRESHOLD = 0.10  # This is our 10% threshold

            # Filter results to only include those above the threshold
            filtered_results = [result for result in search_results if result.score >= RELEVANCE_THRESHOLD]
            
            # If no results meet the threshold, return the "not found" message
            if not filtered_results:
                logging.info(f"Query found results, but all were below the {RELEVANCE_THRESHOLD} threshold.")
                
                # Let's still show the (low-scoring) sources for debugging, just like your screenshot does
                low_citations = [
                    Citation(
                        paper_title=res.payload['paper_title'],
                        section=res.payload['section'],
                        page=res.payload['page'],
                        relevance_score=res.score
                    ) for res in search_results # Use the original, unfiltered results
                ]
                
                return QueryResponse(
                    answer="Based on the provided context, I could not find an answer to that question.", 
                    citations=low_citations, 
                    sources_used=sorted(list(set(c.paper_title for c in low_citations))), 
                    confidence=search_results[0].score # Report the top, low score
                )
            # --- END OF NEW THRESHOLD LOGIC ---


            # 4. Build context and citations from the *filtered* results
            context = ""
            citations_map = {} # Use dict to store unique citations
            scores = []

            # IMPORTANT: Iterate over the filtered_results now
            for result in filtered_results:
                payload = result.payload
                context += f"Source (Paper: '{payload['paper_title']}', Section: '{payload['section']}', Page: {payload['page']}):\n"
                context += f"{payload['content']}\n---\n"
                
                # Store citation info
                citation_key = f"{payload['paper_id']}_{payload['page']}"
                if citation_key not in citations_map:
                     citations_map[citation_key] = Citation(
                        paper_title=payload['paper_title'],
                        section=payload['section'],
                        page=payload['page'],
                        relevance_score=result.score
                    )
                scores.append(result.score)

            # 5. Build the prompt for the LLM
            prompt = self._build_prompt(request.question, context)
            
            # 6. Call the LLM to get an answer
            llm_answer = await self._call_llm(prompt)
            
            # 7. Post-process and format the response
            final_citations = list(citations_map.values())
            sources_used = sorted(list(set(c.paper_title for c in final_citations)))
            avg_confidence = statistics.mean(scores) if scores else 0.0

            response = QueryResponse(
                answer=llm_answer,
                citations=final_citations,
                sources_used=sources_used,
                confidence=avg_confidence
            )
            
            # 8. Save to history
            end_time = time.time()
            try:
                history_collection = mongo_service.get_history_collection()
                history_record = {
                    "timestamp": datetime.utcnow(),
                    "query_text": request.question,
                    "paper_ids_filter": request.paper_ids, 
                    "top_k": request.top_k,
                    "response_answer": response.answer,
                    "response_sources": response.sources_used,
                    "response_confidence": response.confidence,
                    "response_time_ms": int((end_time - start_time) * 1000)
                }
                history_collection.insert_one(history_record)
                logging.info("Query history saved successfully.")
            except Exception as e:
                logging.error(f"Failed to save query history: {e}")
            
            return response 
            
        except Exception as e:
            logging.error(f"Error in RAG pipeline: {e}")
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=500, detail=f"Error in RAG pipeline: {str(e)}")
    def _build_prompt(self, question: str, context: str) -> str:
        """
        Builds the final prompt string for the LLM.
        """
        return f"""
        You are an expert Research Assistant. Your task is to answer the user's question based *only* on the provided context.
        
        Follow these rules strictly:
        1.  Answer *only* using the information from the "Source" text provided.
        2.  Do not use any outside knowledge, personal opinions, or information not in the context.
        3.  If the answer is not in the context, state: "Based on the provided context, I could not find an answer to that question."
        4.  Be concise and directly answer the question.
        
        ---
        CONTEXT:
        {context}
        ---
        
        QUESTION:
        {question}
        
        ---
        
        ANSWER:
        """
        
    async def _call_llm(self, prompt: str) -> str:
        """
        Calls the configured LLM API (DeepSeek or Ollama).
        """
        logging.info(f"Calling LLM provider: {self.llm_provider}")
        
        if self.llm_provider == "deepseek":
            headers = {
                "Authorization": f"Bearer {self.llm_api_key}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": "You are a helpful research assistant."},
                    {"role": "user", "content": prompt}
                ]
            }
        elif self.llm_provider == "ollama":
            headers = {}
            payload = {
                "model": self.llm_model,
                "prompt": prompt,
                "stream": False
            }
        
        # --- ADD THESE LOGS ---
        logging.debug(f"LLM Request URL: {self.llm_api_url}")
        logging.debug(f"LLM Request Headers: {headers}")
        logging.debug(f"LLM Request Payload: {payload}")
        # --- END OF ADDED LOGS ---
        
        try:
            logging.info("Attempting to send request to LLM...") # <-- ADD
            response = await self.http_client.post(self.llm_api_url, headers=headers, json=payload)
            logging.info(f"LLM response status code: {response.status_code}") # <-- ADD
            response.raise_for_status()  # Raise an exception for bad status codes

            logging.info("Attempting to parse LLM response JSON...") # <-- ADD
            data = response.json()
            logging.info("LLM response JSON parsed successfully.") # <-- ADD
            response = await self.http_client.post(self.llm_api_url, headers=headers, json=payload)
            response.raise_for_status()  # Raise an exception for bad status codes
            
            data = response.json()
            
            # --- THIS IS THE FIX ---
            if self.llm_provider == "deepseek":
                if 'choices' not in data:
                     raise Exception(f"Unexpected response from DeepSeek: {data}")
                answer = data['choices'][0]['message']['content']
                
            elif self.llm_provider == "ollama":
                if 'response' in data:
                    answer = data['response']
                elif 'error' in data:
                    # If Ollama sent back an error, raise it so we can see it
                    raise Exception(f"Ollama error: {data['error']}")
                else:
                    # If it's an unexpected format
                    raise Exception(f"Unexpected response from Ollama: {data}")
            # --- END OF FIX ---
                
            return answer.strip()
        
        # --- NEW, SPECIFIC TIMEOUT CATCH ---
        except httpx.TimeoutException:
            logging.error("LLM call TIMED OUT after 120 seconds.")
            raise Exception("Failed to call LLM: The request timed out. The local model may be too slow.")
            
        except httpx.HTTPStatusError as e:
            logging.error(f"LLM API error (Status {e.response.status_code}): {e.response.text}")
            raise Exception(f"LLM API error: {e.response.text}")
        except Exception as e:
            logging.error(f"Failed to call LLM: {e}")
            # This will now pass the more detailed error message
            raise Exception(f"Failed to call LLM: {str(e)}")

# Create a single instance
rag_pipeline_service = RagPipelineService()