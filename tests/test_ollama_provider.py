import asyncio
from unittest.mock import patch

from app.api.schemas import ChatCompletionRequest, ChatMessage
from app.providers import ollama as ollama_provider


class DummyResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class DummyAsyncClient:
    def __init__(self, *args, **kwargs):
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def post(self, url, json=None, timeout=None, headers=None):
        self.calls.append(
            {"url": url, "json": json, "timeout": timeout, "headers": headers})
        return DummyResponse({"message": {"content": "hello from ollama"}})


def test_call_local_model_uses_ollama_api():
    request = ChatCompletionRequest(
        messages=[ChatMessage(role="user", content="hello")])

    with patch.object(ollama_provider.httpx, "AsyncClient", DummyAsyncClient):
        response = asyncio.run(
            ollama_provider.call_local_model(request, "qwen:0.5b"))

    assert response.model == "qwen:0.5b"
    assert response.choices[0].message.content == "hello from ollama"
