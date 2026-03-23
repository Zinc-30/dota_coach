"""
S05 FastAPI application entry point
"""
import sys
import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

# Add backend dir to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

# Import routers
from api.v1 import recognition, entities, recommendations


# Initialize shared services at startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management"""
    # Startup
    print("[S05] Initializing recognition service...")
    yield
    # Shutdown
    print("[S05] Shutting down...")


app = FastAPI(
    title="DOTA Coach - Recognition Backend",
    description="S05: Recognition API & DraftState Assembly",
    version="0.1.0",
    lifespan=lifespan
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(recognition.router, prefix="/api/v1", tags=["recognition"])
app.include_router(entities.router, prefix="/api/v1", tags=["entities"])
app.include_router(recommendations.router, prefix="/api/v1", tags=["recommendations"])


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "service": "DOTA Coach - S05 Recognition API",
        "version": "0.1.0",
        "status": "operational"
    }


@app.get("/health")
async def health():
    """Kubernetes-style health check"""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
