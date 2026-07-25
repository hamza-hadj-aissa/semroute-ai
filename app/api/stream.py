import asyncio
import json
import time
import uuid
from typing import AsyncGenerator

import httpx

from app.api.schemas import (ChatCompletionChunk, ChatCompletionChunkChoice,
                             ChatCompletionChunkDelta)


async def simulate_stream(content: str, model_name: str) -> AsyncGenerator[str, None]:
    """Simulates a stream for cache hits or local mocks token-by-token."""
    chunk_id = f"chatcmpl-chunk-{uuid.uuid4().hex}"
    created = int(time.time())

    # 1. Yield the initial role chunk
    initial_chunk = ChatCompletionChunk(
        id=chunk_id, object="chat.completion.chunk", created=created, model=model_name,
        choices=[
            ChatCompletionChunkChoice(
                index=0,
                delta=ChatCompletionChunkDelta(role="assistant"),
                finish_reason=None
            )
        ]
    )
    yield f"data: {initial_chunk.model_dump_json(exclude_none=True)}\n\n"

    # 2. Yield the content word by word to simulate LLM generation
    words = content.split(" ")
    for i, word in enumerate(words):
        # Add space back to words except the last one
        text = word + " " if i < len(words) - 1 else word
        chunk = ChatCompletionChunk(
            id=chunk_id, object="chat.completion.chunk", created=created, model=model_name,
            choices=[
                ChatCompletionChunkChoice(
                    index=0, delta=ChatCompletionChunkDelta(content=text), finish_reason=None
                )
            ]
        )
        await asyncio.sleep(0.02)  # Artificial latency (20ms per token)
        yield f"data: {chunk.model_dump_json(exclude_none=True)}\n\n"

    # 3. Yield the stop chunk
    stop_chunk = ChatCompletionChunk(
        id=chunk_id, object="chat.completion.chunk", created=created, model=model_name,
        choices=[
            ChatCompletionChunkChoice(
                index=0, delta=ChatCompletionChunkDelta(), finish_reason="stop"
            )
        ]
    )
    yield f"data: {stop_chunk.model_dump_json(exclude_none=True)}\n\n"
    yield "data: [DONE]\n\n"


async def pass_through_stream(request_json: dict, api_key: str) -> AsyncGenerator[str, None]:
    """Connects to OpenAI and streams the Server-Sent Events directly to the client."""
    async with httpx.AsyncClient() as client:
        async with client.stream(
            "POST",
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}",
                     "Content-Type": "application/json"},
            json=request_json,
            timeout=30.0
        ) as response:
            # Read the SSE stream line by line and pass it to our client
            async for line in response.aiter_lines():
                if line:
                    yield f"{line}\n\n"
