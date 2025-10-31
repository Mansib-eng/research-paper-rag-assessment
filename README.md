
# Research Paper Assistant RAG System

This project is a Retrieval-Augmented Generation (RAG) service built with FastAPI. It allows users to upload PDF research papers, stores their content in a vector database (Qdrant) and metadata in MongoDB, and provides an API to ask natural language questions about the ingested documents.

The system features:
* **Simple Web UI:** A user-friendly interface for uploading papers and asking questions.
* **Analytics Dashboard:** A separate page to view query history and popular topics.
* **Full API:** A complete set of API endpoints for management, querying, and analytics.
* **Containerized:** The entire application stack (API, Vector DB, Metadata DB) can be run with a single Docker Compose command.

---

## 🏗️ System Architecture

The system follows a standard RAG pattern, separating concerns into distinct services:

1.  **Client:** The simple Web UI (or any HTTP client like the `/docs` UI or `curl`) that sends requests to the API.
2.  **FastAPI Backend:** The central application that handles all API logic.
    * **API Routes (`routes.py`):** Defines all endpoints.
    * **Document Processor (`pdf_processor.py`):** Uses PyMuPDF to extract text and section data from uploaded PDFs.
    * **Embedding Service (`embedding_service.py`):** Uses Sentence Transformers to convert text chunks into vector embeddings.
    * **RAG Pipeline (`rag_pipeline.py`):** Orchestrates the query process:
        1.  Embeds the user's question.
        2.  Searches **Qdrant** for relevant text chunks.
        3.  Constructs a prompt with the question and retrieved context.
        4.  Sends the prompt to an LLM (Ollama or DeepSeek).
        5.  Saves the query results to **MongoDB**.
3.  **Qdrant (Vector DB):** Stores the vector embeddings of all text chunks for fast similarity search.
4.  **MongoDB (Metadata DB):** Stores paper metadata (title, authors, etc.) and the query history.
5.  **LLM (Ollama/DeepSeek):** The language model that generates the final answer based on the provided context.

```mermaid
graph LR
    subgraph User
        A[Client / Web UI]
    end

    subgraph "FastAPI Backend (Container)"
        B(API Endpoints)
        C[Document Processor]
        D[Embedding Service]
        G[RAG Pipeline]
        
        B -- /api/papers/upload --> C
        B -- /api/query --> G
        B -- /api/papers/... --> F(MongoDB)
        B -- /api/queries/... --> F
    end

    subgraph "Data Stores (Docker Containers)"
        E(Qdrant DB - Vectors)
        F(MongoDB - Metadata & History)
    end
    
    subgraph "AI Services"
        H(LLM Service: Ollama or DeepSeek)
    end

    %% --- Data Flows ---
    C -- Extracted Text --> D
    D -- Embeddings --> E
    C -- Metadata --> F
    
    G -- Embed Query --> D
    G -- Search --> E
    G -- Get Context Chunks --> E
    G -- Build Prompt --> H
    H -- Generated Answer --> G
    G -- Save --> F
    G -- Final Response --> B
    A -- HTTP Request --> B
```
  
---
## 🛠️ Setup Instructions

**Prerequisites**

- Python 3.10+ (Only needed for local testing)

  

- Docker Desktop: Must be installed and running.

  

- Ollama (Optional): If you plan to use a local LLM. Download here.

  

### Step 1: Clone the Repository

```
git clone [https://github.com/YOUR_USERNAME/research-paper-rag.git](https://github.com/YOUR_USERNAME/research-paper-rag.git)
cd research-paper-rag
```

### Step 2: Create Environment File

Make a copy of the example `.env` file.
```
# On Windows
copy .env.example .env

# On macOS/Linux
cp .env.example .env
```
### Step 3: Configure Environment File

Open the new `.env` file and fill in your details. **You must use the Docker service names** (e.g., `mongo_rag`, `qdrant_rag`) as shown below.
```
# --- THIS FILE IS FOR DOCKER-COMPOSE ---

# Database URLs (Use service names, not localhost)
MONGO_URI="mongodb://mongo_rag:27017/"
QDRANT_URL="http://qdrant_rag:6333"

# Embedding Model
EMBEDDING_MODEL_NAME="all-MiniLM-L6-v2"

# --- CHOOSE ONE LLM OPTION ---

# Option 1: Local Ollama (Free, but needs powerful PC)
# LLM_PROVIDER="ollama"
# OLLAMA_API_BASE="http://localhost:11434"
# OLLAMA_MODEL="tinyllama" # or phi, gemma:2b

# Option 2: DeepSeek API (Reliable, has costs)
LLM_PROVIDER="deepseek"
DEEPSEEK_API_KEY="YOUR_API_KEY_HERE"
DEEPSEEK_API_BASE="https://api.deepseek.com"
```
**Note on Ollama:** `OLLAMA_API_BASE` uses `localhost` because the Ollama service runs on your host machine, not inside the Docker network.

### Step 4: Prepare Local LLM (If using Ollama)

If you set `LLM_PROVIDER="ollama"`, you must pull the model.

1.  Make sure Ollama is installed and running.
    
2.  In a separate terminal, pull the model specified in your `.env`:
```
ollama pull tinyllama
```
---
## ▶️ How to Run the Application

With Docker Desktop running, you only need one command to run the entire application.

### Start the Application:

From the project's root directory, run:
```
docker-compose up --build
```
-   `--build` is only needed the first time or after you change code (e.g., in `src/` or `frontend/`).
    
-   To start the app without rebuilding, just use: `docker-compose up`
    

### Stop the Application:

Press `Ctrl+C` in the terminal where `docker-compose` is running.

### Access the Application:

-   **Main Web UI:** `http://localhost:8000/`
    
-   **Analytics Dashboard:** `http://localhost:8000/analytics`
    
-   **API Docs (Swagger):** `http://localhost:8000/docs`

---
## 📖 API Endpoint Documentation

All endpoints are available to test at the **`http://localhost:8000/docs`** interactive UI.

### Main Endpoints

-   `GET /`: Serves the main web UI.
    
-   `GET /analytics`: Serves the analytics dashboard.
    
-   `POST /api/papers/upload`: Uploads a single PDF paper.
    
    -   **Body:** `multipart/form-data`
        
-   `POST /api/query`: Asks a question to the RAG pipeline.
    
    -   **Body (JSON):** `{ "question": "string", "top_k": int, "paper_ids": [string] }`
        
-   `GET /api/papers`: Returns a JSON list of all uploaded papers.
    
-   `GET /api/papers/{paper_id}`: Returns metadata for a single paper.
    
    -   **Parameter:** `paper_id` (string).
        
-   `DELETE /api/papers/{paper_id}`: Deletes a paper from MongoDB and Qdrant.
    
    -   **Parameter:** `paper_id` (string).
        
-   `GET /api/queries/history`: Returns a JSON list of the most recent queries.
    
-   `GET /api/analytics/popular`: Returns a JSON list of the most frequently asked questions.
---
## 💻 Example `curl` Commands

### 1. Upload a Paper

(Assumes `paper_1.pdf` is in a `sample_papers` directory)
```
curl -X 'POST' \
  'http://localhost:8000/api/papers/upload' \
  -H 'accept: application/json' \
  -H 'Content-Type: multipart/form-data' \
  -F 'file=@sample_papers/paper_1.pdf;type=application/pdf'
  ```
  ### 2. Query a Paper
  ```
  curl -X 'POST' \
  'http://localhost:8000/api/query' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
    "question": "What are the two major sustainability issues of blockchain?",
    "top_k": 3
  }'
  ```
  ### 3. List All Papers
  ```
  curl -X 'GET' \
  'http://localhost:8000/api/papers' \
  -H 'accept: application/json'
  ```
 ### 4. Get Query History
 ```
 curl -X 'GET' \
  'http://localhost:8000/api/queries/history' \
  -H 'accept: application/json'
  ```
  ### 5. Get Popular Topics
  ```
  curl -X 'GET' \
  'http://localhost:8000/api/analytics/popular' \
  -H 'accept: application/json'
  ````
  