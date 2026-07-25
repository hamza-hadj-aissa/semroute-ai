from contextlib import asynccontextmanager

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

from app.api.routes import router as api_router
from app.cache.semantic_cache import init_qdrant_collection
from app.core.config import settings
from app.core.dependencies import get_qdrant


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize Qdrant collection
    print("Initializing Qdrant collection...")
    client = await get_qdrant()
    await init_qdrant_collection(client)
    yield
    # Shutdown (cleanup can go here)
    print("Shutting down SemRoute-AI...")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Semantic Gateway for LLM Inference",
    lifespan=lifespan
)

app.include_router(api_router)
Instrumentator().instrument(app).expose(app, endpoint="/metrics")
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
