from collections.abc import AsyncIterator

from fastapi.testclient import TestClient

from app.main import create_app
from app.models import Article, ChatMessage, Length, Tone
from app.services.cache import SummaryCache, get_summary_cache
from app.services.llm_provider import ChatChunk, get_llm_provider


class FakeLLMProvider:
    def __init__(self, summary_text: str = "Generated summary.", should_fail: bool = False) -> None:
        self.summary_text = summary_text
        self.should_fail = should_fail
        self.calls = 0

    async def generate_summary(self, article: Article, tone: Tone, length: Length) -> str:
        self.calls += 1
        if self.should_fail:
            raise RuntimeError("Rate limit simulated")
        return f"{self.summary_text} [{tone.value}:{length.value}]"

    async def stream_chat(
        self, system_prompt: str, messages: list[ChatMessage], use_search: bool = True
    ) -> AsyncIterator[ChatChunk]:
        yield ChatChunk(token="ok")


def test_summarize_seeded_cache_hit_skips_llm() -> None:
    app = create_app()
    fake = FakeLLMProvider()
    app.dependency_overrides[get_llm_provider] = lambda: fake
    app.dependency_overrides[get_summary_cache] = lambda: SummaryCache()
    client = TestClient(app)

    resp = client.post(
        "/api/articles/nvidia-ceo-jensen-huang-reinstatement-market-surge/summarize",
        json={"tone": "classic_editorial", "length": "standard"},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["cached"] is True
    assert body["fallback"] is False
    assert fake.calls == 0


def test_summarize_cache_miss_calls_llm_then_caches() -> None:
    app = create_app()
    fake = FakeLLMProvider(summary_text="Executive summary")
    isolated_cache = SummaryCache()
    app.dependency_overrides[get_llm_provider] = lambda: fake
    app.dependency_overrides[get_summary_cache] = lambda: isolated_cache
    client = TestClient(app)

    first = client.post(
        "/api/articles/nvidia-ceo-jensen-huang-reinstatement-market-surge/summarize",
        json={"tone": "executive_brief", "length": "quick"},
    )
    assert first.status_code == 200
    assert first.json()["cached"] is False
    assert first.json()["fallback"] is False
    assert "Executive summary [executive_brief:quick]" == first.json()["summary"]
    assert fake.calls == 1

    second = client.post(
        "/api/articles/nvidia-ceo-jensen-huang-reinstatement-market-surge/summarize",
        json={"tone": "executive_brief", "length": "quick"},
    )
    assert second.status_code == 200
    assert second.json()["cached"] is True
    assert fake.calls == 1


def test_summarize_graceful_fallback_on_llm_error() -> None:
    app = create_app()
    failing = FakeLLMProvider(should_fail=True)
    app.dependency_overrides[get_llm_provider] = lambda: failing
    app.dependency_overrides[get_summary_cache] = lambda: SummaryCache()
    client = TestClient(app)

    resp = client.post(
        "/api/articles/meta-launches-autonomous-ai-agent-muse/summarize",
        json={"tone": "eli5", "length": "deep_dive"},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["fallback"] is True
    assert body["cached"] is True
    assert len(body["summary"]) > 100
