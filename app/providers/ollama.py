import time
import uuid

from app.api.schemas import (ChatCompletionRequest, ChatCompletionResponse,
                             ChatCompletionResponseChoice, ChatMessage)
from app.core.config import settings


async def call_local_model(request: ChatCompletionRequest, model_name: str) -> ChatCompletionResponse:
    """
    Mocks a call to a local model (like Ollama or vLLM).
    """
    if model_name == settings.TINY_MODEL_NAME:
        time.sleep(0.5)  # Simulate processing time for tiny model
        mock_response_content = f"[Handled by Local Model: {model_name}] I am a lightweight local model. I handled your simple request to save cloud costs!"
    elif model_name == settings.SMALL_MODEL_NAME:
        time.sleep(1)  # Simulate processing time for small model
        mock_response_content = f"[Handled by Local Model: {model_name}] I am a more capable local model. I handled your moderately complex request efficiently!"

    return ChatCompletionResponse(
        id=f"chatcmpl-local-{uuid.uuid4().hex}",
        created=int(time.time()),
        model=model_name,
        choices=[
            ChatCompletionResponseChoice(
                index=0,
                message=ChatMessage(
                    role="assistant",
                    content=mock_response_content
                ),
                finish_reason="stop"
            )
        ]
    )
