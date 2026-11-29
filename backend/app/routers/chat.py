from collections.abc import AsyncIterator
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.models import ChatRequest, GroundingSource
from app.services.grounding import format_grounding_context, search_web_grounding
from app.services.llm_provider import LLMProvider, get_llm_provider
from app.services.prompts import (
    build_article_chat_system_prompt,
    build_assistant_chat_system_prompt,
)
from app.services.store import get_article_by_slug, load_articles


router = APIRouter(prefix="/api", tags=["chat"])


def _format_sse(payload: dict[str, object]) -> str:
    return f"data: {json.dumps(payload)}\n\n"


def _create_sse_response(
    llm: LLMProvider,
    system_prompt: str,
    payload: ChatRequest,
    pre_sources: list[GroundingSource] | None = None,
) -> StreamingResponse:
    """Shared SSE streaming handler for both Article Q&A and News Assistant."""

    async def event_stream() -> AsyncIterator[str]:
        collected_sources: list[GroundingSource] = list(pre_sources or [])
        seen_urls = {s.url for s in collected_sources}
        try:
            async for chunk in llm.stream_chat(
                system_prompt=system_prompt,
                messages=payload.messages,
                use_search=not bool(pre_sources),
            ):
                if chunk.token:
                    yield _format_sse({"type": "token", "content": chunk.token})
                if chunk.sources:
                    for src in chunk.sources:
                        if src.url not in seen_urls:
                            seen_urls.add(src.url)
                            collected_sources.append(src)
            if collected_sources:
                yield _format_sse(
                    {
                        "type": "sources",
                        "sources": [s.model_dump() for s in collected_sources],
                    }
                )
            yield _format_sse({"type": "done"})
        except Exception as exc:
            yield _format_sse({"type": "error", "message": str(exc)})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


async def _run_grounding(
    user_question: str,
    article_headline: str | None = None,
) -> tuple[str, list[GroundingSource]]:
    """Invoke live web/news grounding safely without blocking chat if search fails."""
    try:
        evidence, sources = await search_web_grounding(
            user_question, article_headline=article_headline
        )
        return format_grounding_context(evidence), sources
    except Exception:
        return "", []


@router.get("/tools/grounding", tags=["tools"])
async def grounding_search_tool(
    q: str = Query(min_length=2),
    headline: str | None = Query(default=None),
) -> dict[str, object]:
    """Direct diagnostic/tool endpoint returning live DuckDuckGo + Google News grounding evidence."""
    evidence, sources = await search_web_grounding(q, article_headline=headline)
    return {
        "query": q,
        "count": len(evidence),
        "sources": [s.model_dump() for s in sources],
        "evidence": [
            {
                "title": ev.title,
                "url": ev.url,
                "snippet": ev.snippet,
                "published_at": ev.published_at,
                "origin": ev.origin,
            }
            for ev in evidence
        ],
    }


@router.post("/articles/{slug}/chat")
async def article_chat(
    slug: str,
    payload: ChatRequest,
    llm: LLMProvider = Depends(get_llm_provider),
) -> StreamingResponse:
    """Stream article-scoped conversational Q&A with live web/news grounding."""
    article = get_article_by_slug(slug)
    if article is None:
        raise HTTPException(status_code=404, detail=f"Article '{slug}' not found")

    latest_question = payload.messages[-1].content
    grounding_context, sources = await _run_grounding(
        latest_question, article_headline=article.headline
    )
    system_prompt = build_article_chat_system_prompt(
        article, payload.tone, grounding_context=grounding_context
    )
    return _create_sse_response(llm, system_prompt, payload, pre_sources=sources)


@router.post("/assistant/chat")
async def assistant_chat(
    payload: ChatRequest,
    llm: LLMProvider = Depends(get_llm_provider),
) -> StreamingResponse:
    """Stream cross-story News Assistant briefing & Q&A with live web/news grounding."""
    articles = load_articles()
    latest_question = payload.messages[-1].content
    grounding_context, sources = await _run_grounding(latest_question)
    system_prompt = build_assistant_chat_system_prompt(
        articles, payload.tone, grounding_context=grounding_context
    )
    return _create_sse_response(llm, system_prompt, payload, pre_sources=sources)
