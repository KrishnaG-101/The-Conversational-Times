from functools import lru_cache
import json
from pathlib import Path

from app.models import Article, ArticleSummaryItem


DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "articles.json"


@lru_cache
def load_articles() -> list[Article]:
    """Load and validate curated starter articles from JSON."""
    raw = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    return [Article.model_validate(item) for item in raw]


def list_articles(category: str | None = None) -> list[ArticleSummaryItem]:
    """Return lightweight story card items, optionally filtered by category."""
    articles = load_articles()
    if category and category not in {"Top Stories", "For You", "All"}:
        articles = [a for a in articles if a.category.lower() == category.lower()]
    return [ArticleSummaryItem(**a.model_dump(exclude={"source_context", "cached_summaries"})) for a in articles]


def get_article_by_slug(slug: str) -> Article | None:
    """Look up a single curated article by its slug."""
    for article in load_articles():
        if article.slug == slug:
            return article
    return None
