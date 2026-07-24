import time
import uuid

import httpx
from fastapi import APIRouter, HTTPException

from app.api.schemas import (ChatCompletionRequest, ChatCompletionResponse,
                             ChatCompletionResponseChoice, ChatMessage)
from app.core.config import settings

router = APIRouter()


@router.post("/v1/chat/completions", response_model=ChatCompletionResponse)
async def chat_completions(request: ChatCompletionRequest):
    if not settings.GROQ_API_KEY:
        raise HTTPException(
            status_code=500, detail="GROQ_API_KEY is missing in .env")

    # Phase 1 Passthrough: No cache, no routing yet
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{settings.GROQ_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                    "Content-Type": "application/json"
                },
                json=request.model_dump(exclude_none=True),
                timeout=settings.LLM_TIMEOUT
            )
            response.raise_for_status()
            data = response.json()

            # Reconstruct response to ensure schema compliance
            return ChatCompletionResponse(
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
        except httpx.HTTPStatusError as e:
            raise HTTPException(
                status_code=e.response.status_code, detail=e.response.text)
