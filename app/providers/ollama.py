import time
import uuid

import httpx

from app.api.schemas import (ChatCompletionRequest, ChatCompletionResponse,
                             ChatCompletionResponseChoice, ChatMessage)
from app.core.config import settings


async def call_local_model(request: ChatCompletionRequest, model_name: str) -> ChatCompletionResponse:
    """Call a local model served by Ollama via its OpenAI-compatible API."""
    payload = {
        "model": model_name,
        "messages": [message.model_dump() for message in request.messages],
        "stream": False,
    }

    if request.temperature is not None:
        payload["temperature"] = request.temperature
    if request.max_tokens is not None:
        payload["max_tokens"] = request.max_tokens

    async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT) as client:
        response = await client.post(
            f"{settings.OLLAMA_BASE_URL}/api/chat",
            json=payload,
            headers={"Content-Type": "application/json"},
        )
        response.raise_for_status()
        data = response.json()

    content = data.get("message", {}).get("content", "")

    return ChatCompletionResponse(
        id=f"chatcmpl-local-{uuid.uuid4().hex}",
        created=int(time.time()),
        model=model_name,
        choices=[
            ChatCompletionResponseChoice(
                index=0,
                message=ChatMessage(role="assistant", content=content),
                finish_reason="stop",
            )
        ],
    )
