import time
import uuid

import httpx
from fastapi import APIRouter, Depends, HTTPException
from redis.asyncio import Redis

from app.api.schemas import (ChatCompletionRequest, ChatCompletionResponse,
                             ChatCompletionResponseChoice, ChatMessage)
from app.cache.redis_cache import get_exact_cache, set_exact_cache
from app.core.config import settings
from app.core.dependencies import get_redis

router = APIRouter()


@router.post("/v1/chat/completions", response_model=ChatCompletionResponse)
async def chat_completions(
    request: ChatCompletionRequest,
    redis: Redis = Depends(get_redis),
):
    if not settings.GROQ_API_KEY:
        raise HTTPException(
            status_code=500, detail="GROQ_API_KEY is missing in .env")

    last_message = request.messages[-1] if request.messages else ""

    if last_message:
        # Check for exact match in Redis cache
        cached_response = await get_exact_cache(redis, last_message.content)
        if cached_response:
            # Generate a new unique ID for the cached response
            cached_response.id = f"chatcmpl-cached-exact-{uuid.uuid4().hex}"
            return cached_response

    # No cache hit, proceed to call the LLM provider
    async with httpx.AsyncClient() as client:
        try:
            # Enforce server-side model selection by using the default model from settings
            payload = {
                **request.model_dump(exclude_none=True),
                "model": settings.GROQ_DEFAULT_MODEL,
            }
            response = await client.post(
                f"{settings.GROQ_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                    "Content-Type": "application/json"
                },
                json=payload,
                timeout=settings.LLM_TIMEOUT
            )
            response.raise_for_status()
            data = response.json()

            response_obj = ChatCompletionResponse(
                id=data.get("id", f"chatcmpl-{uuid.uuid4().hex}"),
                created=int(time.time()),
                model=settings.GROQ_DEFAULT_MODEL,
                choices=[
                    ChatCompletionResponseChoice(
                        index=choice["index"],
                        message=ChatMessage(
                            role=choice["message"]["role"],
                            content=choice["message"]["content"]
                        ),
                        finish_reason=choice.get("finish_reason", "stop")
                    ) for choice in data.get("choices", [])
                ]
            )

            # Cache the response in Redis for exact match
            if last_message:
                await set_exact_cache(redis, last_message.content, response_obj)

            return response_obj
        except httpx.HTTPStatusError as e:
            raise HTTPException(
                status_code=e.response.status_code, detail=e.response.text)
