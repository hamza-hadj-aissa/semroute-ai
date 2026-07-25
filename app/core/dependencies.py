from qdrant_client import AsyncQdrantClient
from redis.asyncio import Redis

from app.core.config import settings

# Global instances
redis_client = None
qdrant_client = None


async def get_redis() -> Redis:
    global redis_client
    if redis_client is None:
        redis_client = Redis.from_url(
            settings.REDIS_URL, decode_responses=True)
    return redis_client


async def get_qdrant() -> AsyncQdrantClient:
    global qdrant_client
    if qdrant_client is None:
        qdrant_client = AsyncQdrantClient(url=settings.QDRANT_URL)
    return qdrant_client
