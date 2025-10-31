from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from .api import routes as api_routes  # Import our API routes
import os

# Create the main FastAPI application instance
app = FastAPI(
    title="Research Paper Assistant",
    description="A RAG service to query and understand academic papers.",
    version="0.1.0"
)

# --- NEW STATIC FILES CONFIG ---

# Define the path to the frontend directory
frontend_dir = "frontend"
static_dir = os.path.join(frontend_dir, "static")

# Mount the static files (CSS, JS)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Serve the index.html file at the root URL
@app.get("/")
async def read_index():
    """
    Serves the main index.html file for the web UI.
    """
    index_path = os.path.join(frontend_dir, "index.html")
    if not os.path.exists(index_path):
        return {"error": "index.html not found"}
    return FileResponse(index_path)

# --- END OF NEW CONFIG ---

# --- ADD THIS NEW ENDPOINT ---
@app.get("/analytics")
async def read_analytics():
    """
    Serves the analytics.html file for the analytics UI.
    """
    analytics_path = os.path.join(frontend_dir, "analytics.html")
    if not os.path.exists(analytics_path):
        return {"error": "analytics.html not found"}
    return FileResponse(analytics_path)
# --- END OF NEW ENDPOINT ---


# Include the API router
# This tells the main app to use all the routes defined in api_routes.py
app.include_router(api_routes.router)

# Note: The old read_root function is now replaced by read_index.
# The API docs are still automatically available at /docs

# This is the standard way to run the app with uvicorn
if __name__ == "__main__":
    import uvicorn
    # Uvicorn is our ASGI server
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)