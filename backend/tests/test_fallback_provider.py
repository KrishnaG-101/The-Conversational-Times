from collections.abc import AsyncIterator

import httpx
import pytest

from app.config import Settings
from app.models import Article, ChatMessage, Length, Tone
from app.services.llm_provider import (
    ChatChunk,
    FallbackLLMProvider,
    OpenAICompatibleProvider,
)


def _sample_article() -> Article:
    return Article(
        id="1",
        slug="test-slug",
        category="Tech & AI",
        headline="Test Headline",
        hook="Test hook.",
        published_at="2026-11-29T00:00:00Z",
        source_context="Sample verified news context.",
    )


class FailingProvider:
    async def generate_summary(self, article: Article, tone: Tone, length: Length) -> str:
        raise RuntimeError("429 Primary quota exhausted")

    async def stream_chat(
        self, system_prompt: str, messages: list[ChatMessage], use_search: bool = True
    ) -> AsyncIterator[ChatChunk]:
        raise RuntimeError("429 Primary stream quota exhausted")
        yield ChatChunk()  # pragma: no cover


@pytest.mark.anyio
async def test_openai_compatible_provider_summary_and_stream() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if b'"stream": true' in request.content or b'"stream":true' in request.content:
            sse = (
                'data: {"choices":[{"delta":{"content":"Groq "}}]}\n\n'
                'data: {"choices":[{"delta":{"content":"fallback!"}}]}\n\n'
                "data: [DONE]\n\n"
            )
            return httpx.Response(200, content=sse.encode("utf-8"))
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "Fallback summary text."}}]},
        )

    provider = OpenAICompatibleProvider(
        base_url="https://api.groq.com/openai/v1",
        model="llama-3.3-70b-versatile",
        api_key="test-key",
        transport=httpx.MockTransport(handler),
    )

    summary = await provider.generate_summary(_sample_article(), Tone.GEN_Z, Length.QUICK)
    assert summary == "Fallback summary text."

    tokens = [
        ch.token
        async for ch in provider.stream_chat(
            "System", [ChatMessage(role="user", content="Hi")]
        )
    ]
    assert "".join(tokens) == "Groq fallback!"


@pytest.mark.anyio
async def test_fallback_llm_provider_recovers_when_primary_fails() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if b'"stream": true' in request.content or b'"stream":true' in request.content:
            sse = 'data: {"choices":[{"delta":{"content":"Recovered stream"}}]}\n\ndata: [DONE]\n\n'
            return httpx.Response(200, content=sse.encode("utf-8"))
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "Recovered summary"}}]},
        )

    fallback = OpenAICompatibleProvider(
        base_url="http://localhost:11434/v1",
        model="gemma3:4b",
        transport=httpx.MockTransport(handler),
    )
    chain = FallbackLLMProvider([FailingProvider(), fallback])

    summary = await chain.generate_summary(_sample_article(), Tone.ELI5, Length.QUICK)
    assert summary == "Recovered summary"

    streamed = [
        ch.token
        async for ch in chain.stream_chat("System", [ChatMessage(role="user", content="Q")])
    ]
    assert "".join(streamed) == "Recovered stream"


def test_settings_detects_local_ollama_without_api_key() -> None:
    local_settings = Settings(
        _env_file=None,
        gemini_api_key="gk",
        fallback_base_url="http://localhost:11434/v1",
        fallback_model="gemma3:4b",
        fallback_api_key="",
    )
    assert local_settings.is_fallback_configured is True

    unconfigured_remote = Settings(
        _env_file=None,
        gemini_api_key="gk",
        fallback_base_url="https://api.groq.com/openai/v1",
        fallback_model="llama-3.3-70b-versatile",
        fallback_api_key="",
    )
    assert unconfigured_remote.is_fallback_configured is False
