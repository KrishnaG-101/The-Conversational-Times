from fastapi import APIRouter, Depends, HTTPException, Query

from app.models import (
    ArticleDetailResponse,
    ArticleSummaryItem,
    SummarizeRequest,
    SummarizeResponse,
)
from app.services.cache import SummaryCache, get_summary_cache
from app.services.llm_provider import LLMProvider, get_llm_provider
from app.services.store import get_article_by_slug, list_articles


router = APIRouter(prefix="/api/articles", tags=["articles"])


@router.get("", response_model=list[ArticleSummaryItem])
def get_articles(category: str | None = Query(default=None)) -> list[ArticleSummaryItem]:
    """List curated stories, optionally filtered by editorial category."""
    return list_articles(category=category)


@router.get("/{slug}", response_model=ArticleDetailResponse)
def get_article(slug: str) -> ArticleDetailResponse:
    """Retrieve full details and pre-seeded summaries for a single story."""
    article = get_article_by_slug(slug)
    if article is None:
        raise HTTPException(status_code=404, detail=f"Article '{slug}' not found")
    return ArticleDetailResponse(**article.model_dump(exclude={"source_context"}))


@router.post("/{slug}/summarize", response_model=SummarizeResponse)
async def summarize_article(
    slug: str,
    payload: SummarizeRequest,
    cache: SummaryCache = Depends(get_summary_cache),
    llm: LLMProvider = Depends(get_llm_provider),
) -> SummarizeResponse:
    """Return a cached or freshly generated Tone × Length summary with graceful fallback."""
    article = get_article_by_slug(slug)
    if article is None:
        raise HTTPException(status_code=404, detail=f"Article '{slug}' not found")

    cached_text = cache.get(article, payload.tone, payload.length)
    if cached_text is not None:
        return SummarizeResponse(
            slug=slug,
            tone=payload.tone,
            length=payload.length,
            summary=cached_text,
            cached=True,
            fallback=False,
        )

    try:
        generated = await llm.generate_summary(article, payload.tone, payload.length)
        cache.set(slug, payload.tone, payload.length, generated)
        return SummarizeResponse(
            slug=slug,
            tone=payload.tone,
            length=payload.length,
            summary=generated,
            cached=False,
            fallback=False,
        )
    except Exception:
        fallback_text = cache.get_fallback(article)
        return SummarizeResponse(
            slug=slug,
            tone=payload.tone,
            length=payload.length,
            summary=fallback_text,
            cached=True,
            fallback=True,
        )
