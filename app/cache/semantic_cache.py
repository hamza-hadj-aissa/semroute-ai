import uuid

from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import Distance, PointStruct, VectorParams

from app.api.schemas import ChatCompletionResponse
from app.cache.embeddings import get_embedding

COLLECTION_NAME = "semantic_cache"
SIMILARITY_THRESHOLD = 0.92


async def init_qdrant_collection(client: AsyncQdrantClient):
    """Creates the collection if it doesn't exist."""
    exists = await client.collection_exists(collection_name=COLLECTION_NAME)
    if not exists:
        await client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=384, distance=Distance.COSINE)
        )


async def get_semantic_cache(client: AsyncQdrantClient, prompt: str) -> ChatCompletionResponse | None:
    vector = get_embedding(prompt)

    search_result = await client.query_points(
        collection_name=COLLECTION_NAME,
        query=vector,
        limit=1,
        with_payload=True,
    )

    points = search_result.points

    if points and points[0].score > SIMILARITY_THRESHOLD:
        payload = points[0].payload
        if payload and "response" in payload:
            return ChatCompletionResponse.model_validate(payload["response"])

    return None


async def set_semantic_cache(client: AsyncQdrantClient, prompt: str, response: ChatCompletionResponse):
    vector = get_embedding(prompt)

    await client.upsert(
        collection_name=COLLECTION_NAME,
        points=[
            PointStruct(
                id=uuid.uuid4().hex,
                vector=vector,
                payload={"prompt": prompt, "response": response.model_dump()}
            )
        ]
    )
