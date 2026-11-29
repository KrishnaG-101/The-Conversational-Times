import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass
import json
from threading import Thread
from typing import Any, Protocol

import anyio
from google import genai
from google.genai import types
import httpx

from app.config import DEPRECATED_MODEL_MAP, get_settings
from app.models import Article, ChatMessage, GroundingSource, Length, Tone
from app.services.prompts import build_summary_prompt


FALLBACK_MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
_SEARCH_GROUNDING_DISABLED = False


@dataclass
class ChatChunk:
    """Single unit yielded during streamed LLM chat responses."""

    token: str = ""
    sources: list[GroundingSource] | None = None


class LLMProvider(Protocol):
    """Abstract provider boundary allowing Gemini primary + Groq/Grok/Ollama fallbacks."""

    async def generate_summary(self, article: Article, tone: Tone, length: Length) -> str: ...

    def stream_chat(
        self,
        system_prompt: str,
        messages: list[ChatMessage],
        use_search: bool = True,
    ) -> AsyncIterator[ChatChunk]: ...


def extract_grounding_sources(response: Any) -> list[GroundingSource]:
    """Defensively extract deduplicated web citations from a Gemini response chunk."""
    sources: list[GroundingSource] = []
    seen_urls: set[str] = set()
    candidates = getattr(response, "candidates", None) or []
    for candidate in candidates:
        metadata = getattr(candidate, "grounding_metadata", None)
        if not metadata:
            continue
        chunks = getattr(metadata, "grounding_chunks", None) or []
        for chunk in chunks:
            web = getattr(chunk, "web", None)
            if not web:
                continue
            url = (getattr(web, "uri", None) or "").strip()
            title = (getattr(web, "title", None) or url).strip()
            if url and url not in seen_urls:
                seen_urls.add(url)
                sources.append(GroundingSource(title=title, url=url))
    return sources


class GeminiProvider:
    """Gemini API implementation backed by google-genai SDK with resilient fallback."""

    def __init__(self, api_key: str, model: str) -> None:
        self._api_key = api_key.strip()
        self._model = DEPRECATED_MODEL_MAP.get(model, model)
        self._client = (
            genai.Client(
                api_key=self._api_key,
                http_options=types.HttpOptions(
                    timeout=20000,
                    retry_options=types.HttpRetryOptions(attempts=1),
                ),
            )
            if self._api_key
            else None
        )

    def _require_client(self) -> genai.Client:
        if self._client is None:
            raise RuntimeError("GEMINI_API_KEY is not configured")
        return self._client

    def _candidate_models(self) -> list[str]:
        seen = [self._model]
        for fallback in FALLBACK_MODELS:
            if fallback not in seen:
                seen.append(fallback)
        return seen

    async def generate_summary(self, article: Article, tone: Tone, length: Length) -> str:
        client = self._require_client()
        prompt = build_summary_prompt(article, tone, length)

        def _sync_call() -> str:
            last_err: Exception | None = None
            for model_name in self._candidate_models():
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                    )
                    text = (getattr(response, "text", None) or "").strip()
                    if text:
                        return text
                except Exception as exc:
                    last_err = exc
            raise last_err or RuntimeError("Gemini returned an empty summary")

        return await anyio.to_thread.run_sync(_sync_call)

    async def stream_chat(
        self,
        system_prompt: str,
        messages: list[ChatMessage],
        use_search: bool = True,
    ) -> AsyncIterator[ChatChunk]:
        client = self._require_client()
        contents = [
            types.Content(
                role="model" if msg.role == "assistant" else "user",
                parts=[types.Part.from_text(text=msg.content)],
            )
            for msg in messages
        ]

        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[ChatChunk | Exception | None] = asyncio.Queue()

        def _worker() -> None:
            global _SEARCH_GROUNDING_DISABLED
            try:
                search_modes = (
                    [True, False] if (use_search and not _SEARCH_GROUNDING_DISABLED) else [False]
                )
                last_err: Exception | None = None

                for model_name in self._candidate_models():
                    for search_enabled in search_modes:
                        tools = (
                            [types.Tool(google_search=types.GoogleSearch())]
                            if search_enabled
                            else None
                        )
                        config = types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            tools=tools,
                        )
                        emitted_any = False
                        collected_sources: list[GroundingSource] = []
                        seen_urls: set[str] = set()
                        try:
                            stream = client.models.generate_content_stream(
                                model=model_name,
                                contents=contents,
                                config=config,
                            )
                            for chunk in stream:
                                text = getattr(chunk, "text", None) or ""
                                if text:
                                    emitted_any = True
                                    loop.call_soon_threadsafe(queue.put_nowait, ChatChunk(token=text))
                                for src in extract_grounding_sources(chunk):
                                    if src.url not in seen_urls:
                                        seen_urls.add(src.url)
                                        collected_sources.append(src)
                            if collected_sources:
                                loop.call_soon_threadsafe(
                                    queue.put_nowait, ChatChunk(sources=collected_sources)
                                )
                            if emitted_any or collected_sources:
                                return
                        except Exception as exc:
                            last_err = exc
                            if search_enabled and "429" in str(exc):
                                _SEARCH_GROUNDING_DISABLED = True
                            if emitted_any:
                                raise
                if last_err is not None:
                    raise last_err
            except Exception as exc:
                loop.call_soon_threadsafe(queue.put_nowait, exc)
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, None)

        Thread(target=_worker, daemon=True).start()

        while True:
            item = await queue.get()
            if item is None:
                break
            if isinstance(item, Exception):
                raise item
            yield item


class OpenAICompatibleProvider:
    """Fallback LLMProvider supporting Groq, xAI Grok, Ollama, OpenRouter, and OpenAI."""

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str = "",
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model.strip()
        self._api_key = api_key.strip() or "ollama"
        self._transport = transport

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            timeout=30.0,
            transport=self._transport,
        )

    async def generate_summary(self, article: Article, tone: Tone, length: Length) -> str:
        prompt = build_summary_prompt(article, tone, length)
        payload = {
            "model": self._model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
        }
        async with self._client() as client:
            resp = await client.post(
                f"{self._base_url}/chat/completions",
                headers=self._headers(),
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()

        choices = data.get("choices") or []
        text = ((choices[0].get("message") or {}).get("content") or "").strip() if choices else ""
        if not text:
            raise RuntimeError("Fallback provider returned an empty summary")
        return text

    async def stream_chat(
        self,
        system_prompt: str,
        messages: list[ChatMessage],
        use_search: bool = True,
    ) -> AsyncIterator[ChatChunk]:
        api_messages = [{"role": "system", "content": system_prompt}] + [
            {"role": m.role, "content": m.content} for m in messages
        ]
        payload = {
            "model": self._model,
            "messages": api_messages,
            "stream": True,
        }
        async with self._client() as client:
            async with client.stream(
                "POST",
                f"{self._base_url}/chat/completions",
                headers=self._headers(),
                json=payload,
            ) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    stripped = line.strip()
                    if not stripped.startswith("data:"):
                        continue
                    data_str = stripped[5:].strip()
                    if data_str == "[DONE]":
                        break
                    chunk_json = json.loads(data_str)
                    choices = chunk_json.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    token = delta.get("content") or ""
                    if token:
                        yield ChatChunk(token=token)


class FallbackLLMProvider:
    """Tries configured providers in order until one succeeds (before emitting tokens)."""

    def __init__(self, providers: list[LLMProvider]) -> None:
        self._providers = providers

    async def generate_summary(self, article: Article, tone: Tone, length: Length) -> str:
        last_err: Exception | None = None
        for provider in self._providers:
            try:
                return await provider.generate_summary(article, tone, length)
            except Exception as exc:
                last_err = exc
        raise last_err or RuntimeError("No LLM providers configured")

    async def stream_chat(
        self,
        system_prompt: str,
        messages: list[ChatMessage],
        use_search: bool = True,
    ) -> AsyncIterator[ChatChunk]:
        last_err: Exception | None = None
        for provider in self._providers:
            emitted_any = False
            try:
                async for chunk in provider.stream_chat(
                    system_prompt=system_prompt,
                    messages=messages,
                    use_search=use_search,
                ):
                    if chunk.token or chunk.sources:
                        emitted_any = True
                    yield chunk
                if emitted_any:
                    return
            except Exception as exc:
                last_err = exc
                if emitted_any:
                    raise
        if last_err is not None:
            raise last_err
        raise RuntimeError("No LLM providers configured")


def get_llm_provider() -> LLMProvider:
    """Build the ordered provider chain: Primary Gemini -> Backup Gemini -> Groq/Grok/Ollama."""
    settings = get_settings()
    providers: list[LLMProvider] = []

    if settings.is_gemini_configured:
        providers.append(
            GeminiProvider(
                api_key=settings.gemini_api_key,
                model=settings.effective_gemini_model,
            )
        )
    if settings.is_backup_gemini_configured:
        providers.append(
            GeminiProvider(
                api_key=settings.gemini_backup_api_key,
                model=settings.effective_gemini_model,
            )
        )
    if settings.is_fallback_configured:
        providers.append(
            OpenAICompatibleProvider(
                base_url=settings.fallback_base_url,
                model=settings.effective_fallback_model,
                api_key=settings.fallback_api_key,
            )
        )

    if not providers:
        providers.append(GeminiProvider(api_key="", model=settings.effective_gemini_model))

    if len(providers) == 1:
        return providers[0]
    return FallbackLLMProvider(providers)
