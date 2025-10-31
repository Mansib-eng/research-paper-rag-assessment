# Design and Approach Document

This document outlines the key design decisions, strategies, and trade-offs made during the development of the Research Paper Assistant RAG system.

---

## 1. Chunking Strategy

Our approach to chunking was designed to balance semantic meaning with implementation simplicity.

* **Strategy:** We process PDFs page by page using `pymupdf`. On each page, we use a regular expression to identify common academic section headers (e.g., "Introduction", "Methodology", "Results", "Conclusion"). The text between these headers (or from the start of the page to the first header) is grouped into a single **chunk**. Each chunk is stored with its associated `page_number` and detected `section_name`.

* **Rationale:**
    * **Semantic Context:** This "section-aware" chunking is more semantically meaningful than arbitrary fixed-size splits. A chunk labeled "Methods" is more likely to contain coherent information about that topic, leading to better context for the RAG pipeline.
    * **Metadata:** Storing the `page_number` and `section_name` is critical for providing accurate citations in the final answer.
    * **Simplicity:** This approach is fast and avoids the complexity of full natural language processing (NLP) models just for chunking.

---

## 2. Embedding Model Choice

* **Model:** `all-MiniLM-L6-v2` (from the `sentence-transformers` library).

* **Rationale:**
    * **Performance vs. Size:** This is one of the most popular and well-regarded models for semantic search. It provides a very strong balance between performance (retrieval quality) and resource cost.
    * **Speed:** It's small (90MB) and fast, running efficiently on a CPU, which is crucial for not blocking the ingestion or query process.
    * **Efficiency:** It produces 384-dimensional vectors, which are smaller and faster to search in Qdrant than larger 768 or 1024-dimension vectors from bigger models.

---

## 3. Prompt Engineering Approach

The prompt is the most critical part of controlling the LLM's output. Our prompt in `rag_pipeline.py` is explicitly designed to combat hallucinations and ensure the answer is grounded in the provided documents.

* **Structure:**
    1.  **Role:** We first assign a role: `You are an expert Research Assistant.`
    2.  **Core Directive:** We provide a strict, primary rule: `Your task is to answer the user's question based *only* on the provided context.`
    3.  **Constraints:** We list specific rules, such as `Do not use any outside knowledge...` and `If the answer is not in the context, state: "Based on the provided context, I could not find an answer..."`.
    4.  **Context Injection:** We clearly label the retrieved chunks, including their source metadata (paper title, section, page), and wrap them in a `--- CONTEXT: ---` block.
    5.  **Question Injection:** We clearly label the user's question in a `--- QUESTION: ---` block.
    6.  **Priming:** We end the prompt with `--- ANSWER: ---` to cue the model to begin its response.

* **Rationale:** This structured approach forces the model to act as a "synthesis engine" for the context we provide, not as a general-purpose "knowledge engine." This dramatically increases the trustworthiness of the answer and prevents the model from "helpfully" making up information that isn't in the papers.

---

## 4. Database Schema Design

We use two databases to separate concerns: MongoDB for metadata and Qdrant for vectors.

* **MongoDB (`papers` collection):**
    * **Schema:** `{ _id: str, title: str, authors: [str], year: int, source_filename: str, chunk_ids: [str] }`
    * **Rationale:** MongoDB's flexible document model is perfect for storing paper metadata. The `_id` is set to our Pydantic-generated UUID string (`paper_id`) for a clean, non-database-specific primary key. The most important field is `chunk_ids`, which is an array of all chunk IDs associated with this paper. We use this array to efficiently delete all related vectors from Qdrant when a paper is deleted.

* **MongoDB (`query_history` collection):**
    * **Schema:** `{ timestamp: datetime, query_text: str, top_k: int, response_answer: str, response_sources: [str], response_confidence: float, response_time_ms: int, ... }`
    * **Rationale:** This collection acts as a log for every query. It's designed to be simple and "write-heavy." It captures the query, the response, and performance metrics (`response_time_ms`), which directly feeds our `/analytics` endpoints.

* **Qdrant (`research_papers` collection):**
    * **ID:** The `chunk_id` (a UUID string).
    * **Vector:** The 384-dimension vector from the embedding model.
    * **Payload (Metadata):** `{ paper_id: str, paper_title: str, section: str, page: int, content: str }`
    * **Rationale:** This payload is a key optimization. By storing `paper_title`, `section`, and `page` *with* the vector, our RAG pipeline gets all the information it needs for both context-building and citation-generation in a single search. This avoids a second "lookup" call to MongoDB, making the `/api/query` endpoint much faster.

---

## 5. Trade-offs and Limitations

* **Local LLM vs. Cloud API:** We encountered this directly.
    * **Ollama (Local):** It's free and private. However, it requires a powerful computer. On a resource-constrained machine (low RAM), it resulted in slow responses and timeouts, even with tiny models like `tinyllama`.
    * **DeepSeek (API):** It's extremely fast and powerful, providing high-quality answers. The trade-off is cost (though very low per-query) and a dependency on an external service.
* **Chunking Imperfections:** Our regex-based chunking is fast but imperfect. It can fail on PDFs with non-standard formatting, and it splits sections at page breaks, which could cut a sentence in half. A more complex NLP-based chunker might be more accurate but much slower.
* **Metadata Extraction:** The system relies on the PDF's built-in metadata (`doc.metadata`) for title and authors, which is often missing or incorrect. A more robust solution would involve machine learning models (like Grobid) to parse the first page, but this adds significant complexity.
* **Non-Text Content:** This pipeline **only** processes digital text. It completely ignores and discards information in images, tables, and graphs. It will also fail entirely on scanned (image-based) PDFs.
* **Test Environment:** Our `pytest` setup is effective for separating local and Docker configurations. However, it relies on manually running the Docker Compose stack (`docker-compose up -d`) before running `pytest`. A more advanced CI/CD pipeline would automate this.