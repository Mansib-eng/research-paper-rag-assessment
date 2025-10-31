from fastapi import APIRouter, UploadFile, File, HTTPException
from src.services.mongo_service import mongo_service
from src.services.qdrant_client import qdrant_service
from src.services.pdf_processor import pdf_processor
from src.services.embedding_service import embedding_service
from src.services.rag_pipeline import rag_pipeline_service # <-- ADD THIS
from src.models.query import QueryRequest, QueryResponse   # <-- ADD THIS
from typing import List # <-- ADD THIS IMPORT
from src.models.analytics import QueryHistoryEntry, PopularTopic # <-- ADD THIS
from pymongo import DESCENDING # <-- ADD THIS
from qdrant_client import models as qdrant_models # <-- ADD THIS IMPORT
from src.models.paper import PaperMetadata  # Import our model
import shutil  # For saving the uploaded file
import os
import logging

# Create a new router. This will hold all our API endpoints.
router = APIRouter(
    prefix="/api",  # All routes in this file will start with /api
    tags=["API"]    # This is for organizing in the Swagger/OpenAPI docs
)

@router.get("/health")
def health_check():
    """
    Simple health check endpoint to confirm the API is running.
    """
    return {"status": "ok", "message": "API is running!"}


# --- NEW UPLOAD ENDPOINT ---

@router.post("/papers/upload", status_code=201)
async def upload_paper(file: UploadFile = File(...)):
    """
    Uploads a new research paper (PDF), processes it,
    generates embeddings, and stores everything.
    """
    
    # Create a temporary directory to store uploaded files
    temp_dir = "temp_uploads"
    os.makedirs(temp_dir, exist_ok=True)
    temp_file_path = os.path.join(temp_dir, file.filename)

    try:
        # 1. Save the uploaded file temporarily
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        logging.info(f"Temporarily saved file to {temp_file_path}")

        # 2. Process the PDF
        paper_meta, chunks = pdf_processor.process(temp_file_path, file.filename)
        
        if not paper_meta or not chunks:
            raise HTTPException(status_code=400, detail="Failed to process PDF.")

        # 3. Save paper metadata to MongoDB
        paper_collection = mongo_service.get_paper_collection()
        
        # Convert Pydantic model to dict for Mongo
        meta_dict = paper_meta.dict(by_alias=True)
        
        # --- THIS IS THE FIX ---
        # We use our generated paper_id string as the primary key _id
        meta_dict["_id"] = paper_meta.paper_id
        # ---------------------
        
        paper_collection.insert_one(meta_dict)
        logging.info(f"Saved paper metadata to MongoDB with id {paper_meta.paper_id}")

        # 4. Generate embeddings for chunks
        chunk_contents = [chunk.content for chunk in chunks]
        vectors = embedding_service.embed_text(chunk_contents)
        
        if not vectors:
            raise HTTPException(status_code=500, detail="Failed to generate embeddings.")
        
        # 5. Store chunks and vectors in Qdrant
        # We need to convert our Pydantic Chunk models to dicts for the payload
        chunk_payloads = [chunk.dict() for chunk in chunks]
        
        qdrant_service.upsert_chunks(chunk_payloads, vectors)
        logging.info(f"Stored {len(vectors)} chunks in Qdrant.")

        return {
            "message": "Paper uploaded and processed successfully!",
            "paper_id": paper_meta.paper_id,
            "title": paper_meta.title,
            "chunks_processed": len(chunks)
        }

    except HTTPException as e:
        # Re-raise HTTP exceptions
        raise e
    except Exception as e:
        logging.error(f"Error during file upload: {e}")
        # If anything fails, return a 500 error
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")
    
    finally:
        # 6. Clean up: Close the file and delete the temp file
        file.file.close()
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        logging.info(f"Cleaned up temporary file: {temp_file_path}")
        
@router.post("/query", response_model=QueryResponse)
async def query_papers(request: QueryRequest):
    """
    Query the ingested research papers.
    The RAG pipeline will find relevant chunks and generate an answer.
    """
    try:
        response = await rag_pipeline_service.query(request)
        return response
    except Exception as e:
        # Catch potential exceptions from the pipeline
        if isinstance(e, HTTPException):
            raise e
        logging.error(f"Query endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
@router.get("/papers", response_model=List[PaperMetadata])
async def list_papers():
    """
    Retrieves a list of all papers stored in the system.
    """
    try:
        paper_collection = mongo_service.get_paper_collection()
        # Find all papers, exclude the '_id' field from the response
        papers_cursor = paper_collection.find({}, {"_id": 0}) 
        papers_list = [PaperMetadata(**paper) for paper in papers_cursor]
        return papers_list
    except Exception as e:
        logging.error(f"Error listing papers: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve papers.")


@router.get("/papers/{paper_id}", response_model=PaperMetadata)
async def get_paper_details(paper_id: str):
    """
    Retrieves the details for a specific paper by its ID.
    """
    try:
        paper_collection = mongo_service.get_paper_collection()
        # Find paper by its string UUID, which we stored as _id
        paper_data = paper_collection.find_one({"_id": paper_id})
        
        if not paper_data:
            raise HTTPException(status_code=404, detail="Paper not found.")
            
        # Remove MongoDB's _id before creating the model
        paper_data.pop('_id', None) 
        
        # --- THIS IS THE FIX ---
        # Remove any potential duplicate paper_id from the dict
        paper_data.pop('paper_id', None) 
        # --- END OF FIX ---

        # Now create the model using the ID from the URL and the rest from the DB
        return PaperMetadata(paper_id=paper_id, **paper_data) 
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logging.error(f"Error retrieving paper {paper_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve paper details.")
    
@router.delete("/papers/{paper_id}", status_code=200)
async def delete_paper(paper_id: str):
    """
    Deletes a paper from MongoDB and its associated vectors from Qdrant.
    """
    try:
        paper_collection = mongo_service.get_paper_collection()
        
        # 1. Find the paper metadata in MongoDB first to get chunk_ids
        paper_data = paper_collection.find_one({"_id": paper_id})
        
        if not paper_data:
            raise HTTPException(status_code=404, detail="Paper not found.")
            
        chunk_ids_to_delete = paper_data.get("chunk_ids", [])
        
        # 2. Delete the paper metadata from MongoDB
        delete_result = paper_collection.delete_one({"_id": paper_id})
        
        if delete_result.deleted_count == 0:
            # Should not happen if find_one worked, but good to check
            logging.warning(f"Paper {paper_id} found but not deleted from MongoDB.")
            # We'll proceed to delete from Qdrant anyway
            
        logging.info(f"Deleted paper {paper_id} metadata from MongoDB.")

        # 3. Delete the associated vectors from Qdrant
        if chunk_ids_to_delete:
            qdrant_service.client.delete(
                collection_name=qdrant_service.COLLECTION_NAME,
                points_selector=qdrant_models.PointIdsList(
                    points=chunk_ids_to_delete,
                ),
            )
            logging.info(f"Deleted {len(chunk_ids_to_delete)} vectors from Qdrant for paper {paper_id}.")
        else:
            logging.warning(f"No chunk IDs found for paper {paper_id}, skipping Qdrant delete.")

        return {"message": "Paper deleted successfully", "paper_id": paper_id}

    except HTTPException as he:
        raise he
    except Exception as e:
        logging.error(f"Error deleting paper {paper_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete paper.")
    
@router.get("/queries/history", response_model=List[QueryHistoryEntry])
async def get_query_history(limit: int = 20):
    """
    Retrieves the most recent query history entries.
    """
    try:
        history_collection = mongo_service.get_history_collection()
        # Find the latest queries, sort by timestamp descending
        history_cursor = history_collection.find().sort("timestamp", DESCENDING).limit(limit)
        
        # Convert BSON ObjectId to string for the 'id' field
        history_list = []
        for entry in history_cursor:
            entry['_id'] = str(entry['_id']) # Convert ObjectId to string
            history_list.append(QueryHistoryEntry(**entry))

        return history_list
    except Exception as e:
        logging.error(f"Error retrieving query history: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve query history.")


@router.get("/analytics/popular", response_model=List[PopularTopic])
async def get_popular_topics(limit: int = 10):
    """
    Retrieves the most frequently asked query topics (based on exact query text).
    """
    try:
        history_collection = mongo_service.get_history_collection()
        
        # Use MongoDB aggregation pipeline to group by query_text and count occurrences
        pipeline = [
            {"$group": {"_id": "$query_text", "count": {"$sum": 1}}},
            {"$sort": {"count": DESCENDING}},
            {"$limit": limit}
        ]
        popular_topics_cursor = history_collection.aggregate(pipeline)
        
        # Convert aggregation results to Pydantic model
        popular_topics = [PopularTopic(**topic) for topic in popular_topics_cursor]
        
        return popular_topics
    except Exception as e:
        logging.error(f"Error retrieving popular topics: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve popular topics.")