import time
import uuid

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from qdrant_client import AsyncQdrantClient
from redis.asyncio import Redis

from app.api.schemas import (ChatCompletionRequest, ChatCompletionResponse,
                             ChatCompletionResponseChoice, ChatMessage)
from app.api.stream import pass_through_stream, simulate_stream
from app.cache.redis_cache import get_exact_cache, set_exact_cache
from app.cache.semantic_cache import get_semantic_cache, set_semantic_cache
from app.core.config import settings
from app.core.dependencies import get_qdrant, get_redis
from app.guardrails.scanner import scan_prompt
from app.providers.ollama import call_local_model
from app.router.complexity import evaluate_complexity
from app.router.policy import ComplexityLevel
from app.telemetry.metrics import (CACHE_HITS, CACHE_MISSES, COMPLEXITY_SCORE,
                                   EMBEDDING_LATENCY, IN_FLIGHT_REQUESTS,
                                   LLM_REQUEST_ERRORS, LLM_REQUEST_LATENCY,
                                   ROUTING_DECISIONS, SECURITY_BLOCKS,
                                   STREAM_REQUESTS)

router = APIRouter()


@router.post("/v1/chat/completions", response_model=ChatCompletionResponse)
async def chat_completions(
    request: ChatCompletionRequest,
    redis: Redis = Depends(get_redis),
    qdrant: AsyncQdrantClient = Depends(get_qdrant)
):
    IN_FLIGHT_REQUESTS.inc()
    STREAM_REQUESTS.labels(stream=str(bool(request.stream)).lower()).inc()
    try:
        return await _handle_chat_completion(request, redis, qdrant)
    finally:
        IN_FLIGHT_REQUESTS.dec()


async def _handle_chat_completion(
    request: ChatCompletionRequest,
    redis: Redis,
    qdrant: AsyncQdrantClient,
):
    last_message = request.messages[-1] if request.messages else ""

    if last_message:
        security_report = scan_prompt(last_message.content)
        if not security_report.is_safe:
            SECURITY_BLOCKS.labels(
                threat_type=security_report.threat_types[0]).inc()
            raise HTTPException(
                status_code=403,
                detail={
                    "error": "Prompt rejected due to security concerns.",
                    "risk_score": security_report.risk_score,
                    "threat_types": security_report.threat_types
                }
            )
        # Check for exact match in Redis cache
        exact_hit = await get_exact_cache(redis, last_message.content)
        if exact_hit:
            CACHE_HITS.labels(cache_type="exact").inc()
            print(f"Exact cache hit for prompt: {last_message.content}")
            # Generate a new unique ID for the cached response
            exact_hit.id = f"chatcmpl-cached-exact-{uuid.uuid4().hex}"
            return exact_hit

        with EMBEDDING_LATENCY.time():
            # Check for semantic match in Qdrant cache
            semantic_hit = await get_semantic_cache(qdrant, last_message.content)
        if semantic_hit:
            CACHE_HITS.labels(cache_type="semantic").inc()
            print(f"Semantic cache hit for prompt: {last_message.content}")
            # Generate a new unique ID for the cached response
            semantic_hit.id = f"chatcmpl-cached-semantic-{uuid.uuid4().hex}"
            return semantic_hit

    CACHE_MISSES.inc()
    print(
        f"No cache hit for prompt: {last_message.content if last_message else 'N/A'}")

    # No cache hit, proceed to route based on complexity evaluation
    decision = evaluate_complexity(
        last_message.content if last_message else "")
    COMPLEXITY_SCORE.observe(decision.score)
    print(
        f"Routing decision for prompt: {last_message.content if last_message else 'N/A'} - Level: {decision.level}, Score: {decision.score}, Reason: {decision.reason}")

    if decision.level == ComplexityLevel.LOW or decision.level == ComplexityLevel.MEDIUM:
        # Route to local model (Ollama or vLLM)
        target_model = settings.TINY_MODEL_NAME if decision.level == ComplexityLevel.LOW else settings.SMALL_MODEL_NAME

        ROUTING_DECISIONS.labels(
            complexity_level=decision.level.value,
            destination_model=target_model
        ).inc()

        try:
            with LLM_REQUEST_LATENCY.labels(provider="ollama").time():
                response_obj = await call_local_model(request, target_model)
        except httpx.HTTPStatusError as e:
            LLM_REQUEST_ERRORS.labels(
                provider="ollama",
                status_code=str(e.response.status_code)
            ).inc()
            raise HTTPException(
                status_code=502,
                detail={
                    "error": "Local model provider (Ollama) call failed.",
                    "upstream_status": e.response.status_code,
                    "upstream_body": e.response.text,
                }
            )
        except httpx.RequestError as e:
            LLM_REQUEST_ERRORS.labels(
                provider="ollama", status_code="connection_error").inc()
            raise HTTPException(
                status_code=503,
                detail={"error": f"Could not reach local model provider: {e}"}
            )

        if last_message:
            await set_exact_cache(redis, last_message.content, response_obj)
            await set_semantic_cache(qdrant, last_message.content, response_obj)

        if request.stream:
            return StreamingResponse(
                simulate_stream(
                    response_obj.choices[0].message.content, target_model),
                media_type="text/event-stream"
            )

        return response_obj

    target_model = settings.GROQ_DEFAULT_MODEL
    ROUTING_DECISIONS.labels(
        complexity_level=ComplexityLevel.HIGH.value,
        destination_model=target_model
    ).inc()

    payload = {
        **request.model_dump(exclude_none=True),
        "model": settings.GROQ_DEFAULT_MODEL,
    }

    if request.stream:
        # For streaming, we will pass through the request to GROQ API and stream the response
        return StreamingResponse(
            pass_through_stream(payload, settings.GROQ_API_KEY),
            media_type="text/event-stream"
        )
    else:
        # Route to GROQ API for high complexity prompts
        async with httpx.AsyncClient() as client:
            try:
                with LLM_REQUEST_LATENCY.labels(provider="groq").time():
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
                    model=target_model,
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

                # Save the response in both exact and semantic caches
                if last_message:
                    await set_exact_cache(redis, last_message.content, response_obj)
                    await set_semantic_cache(qdrant, last_message.content, response_obj)

                return response_obj
            except httpx.HTTPStatusError as e:
                LLM_REQUEST_ERRORS.labels(
                    provider="groq",
                    status_code=str(e.response.status_code)
                ).inc()
                raise HTTPException(
                    status_code=e.response.status_code, detail=e.response.text)
            except httpx.RequestError as e:
                LLM_REQUEST_ERRORS.labels(
                    provider="groq", status_code="connection_error").inc()
                raise HTTPException(
                    status_code=503,
                    detail={"error": f"Could not reach GROQ: {e}"}
                )
