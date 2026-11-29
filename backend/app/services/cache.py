from threading import Lock

from app.models import Article, Length, Tone


class SummaryCache:
    """Thread-safe in-memory summary cache backed by pre-seeded article variants."""

    def __init__(self) -> None:
        self._store: dict[tuple[str, str, str], str] = {}
        self._lock = Lock()

    @staticmethod
    def _seed_key(tone: Tone, length: Length) -> str:
        return f"{tone.value}:{length.value}"

    def get(self, article: Article, tone: Tone, length: Length) -> str | None:
        """Return pre-seeded or dynamically cached summary if present."""
        seed_key = self._seed_key(tone, length)
        if seed_key in article.cached_summaries:
            return article.cached_summaries[seed_key]
        with self._lock:
            return self._store.get((article.slug, tone.value, length.value))

    def set(self, slug: str, tone: Tone, length: Length, summary: str) -> None:
        """Store a newly generated summary in the in-memory cache."""
        with self._lock:
            self._store[(slug, tone.value, length.value)] = summary

    @staticmethod
    def get_fallback(article: Article) -> str:
        """Return the best available pre-seeded summary when live generation is unavailable."""
        preferred_order = [
            "classic_editorial:standard",
            "gen_z:quick",
        ]
        for key in preferred_order:
            if key in article.cached_summaries:
                return article.cached_summaries[key]
        if article.cached_summaries:
            return next(iter(article.cached_summaries.values()))
        return article.hook


_summary_cache = SummaryCache()


def get_summary_cache() -> SummaryCache:
    """Return the singleton summary cache instance."""
    return _summary_cache
