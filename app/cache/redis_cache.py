import hashlib

from redis.asyncio import Redis

from app.api.schemas import ChatCompletionResponse


def generate_cache_key(prompt: str) -> str:
    """Generates a unique SHA-256 key for an exact prompt string."""
    return f"exact_cache:{hashlib.sha256(prompt.encode()).hexdigest()}"


async def get_exact_cache(redis: Redis, prompt: str) -> ChatCompletionResponse | None:
    key = generate_cache_key(prompt)
    cached_data = await redis.get(key)
    if cached_data:
        return ChatCompletionResponse.model_validate_json(cached_data)
    return None


async def set_exact_cache(redis: Redis, prompt: str, response: ChatCompletionResponse, ttl_seconds: int = 3600):
    key = generate_cache_key(prompt)
    await redis.set(key, response.model_dump_json(), ex=ttl_seconds)
