from collections.abc import AsyncIterator
import json

from fastapi.testclient import TestClient
import pytest

from app.main import create_app
from app.models import Article, ChatMessage, GroundingSource, Length, Tone
from app.routers import chat as chat_router
from app.services.llm_provider import ChatChunk, extract_grounding_sources, get_llm_provider


class FakeStreamingLLM:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.last_system_prompt = ""

    async def generate_summary(self, article: Article, tone: Tone, length: Length) -> str:
        return "unused"

    async def stream_chat(
        self,
        system_prompt: str,
        messages: list[ChatMessage],
        use_search: bool = True,
    ) -> AsyncIterator[ChatChunk]:
        self.last_system_prompt = system_prompt
        if self.fail:
            raise RuntimeError("Gemini quota exceeded")
        yield ChatChunk(token="NVIDIA jumped ")
        yield ChatChunk(token="31.5% on Nov 23.")
        yield ChatChunk(
            sources=[
                GroundingSource(title="NVIDIA Investor News", url="https://nvidia.com/news"),
            ]
        )


def _parse_sse_events(raw: str) -> list[dict[str, object]]:
    events = []
    for block in raw.strip().split("\n\n"):
        if block.startswith("data: "):
            events.append(json.loads(block[6:]))
    return events


def test_article_chat_streams_tokens_and_sources(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_grounding(q: str, article_headline: str | None = None):
        return (
            "LIVE WEB & NEWS GROUNDING RESULTS:\n[1] Reuters Deal Report",
            [GroundingSource(title="Reuters Deal Report", url="https://reuters.com/deal")],
        )

    monkeypatch.setattr(chat_router, "_run_grounding", fake_grounding)
    app = create_app()
    fake = FakeStreamingLLM()
    app.dependency_overrides[get_llm_provider] = lambda: fake
    client = TestClient(app)

    resp = client.post(
        "/api/articles/nvidia-ceo-jensen-huang-reinstatement-market-surge/chat",
        json={
            "tone": "gen_z",
            "messages": [{"role": "user", "content": "What was the stock market impact?"}],
        },
    )

    assert resp.status_code == 200
    events = _parse_sse_events(resp.text)
    assert events[0] == {"type": "token", "content": "NVIDIA jumped "}
    assert events[1] == {"type": "token", "content": "31.5% on Nov 23."}
    assert events[2] == {
        "type": "sources",
        "sources": [
            {"title": "Reuters Deal Report", "url": "https://reuters.com/deal"},
            {"title": "NVIDIA Investor News", "url": "https://nvidia.com/news"},
        ],
    }
    assert events[3] == {"type": "done"}
    assert "Gen Z" in fake.last_system_prompt
    assert "Reuters Deal Report" in fake.last_system_prompt


def test_assistant_chat_streams_across_all_stories(monkeypatch: pytest.MonkeyPatch) -> None:
    async def empty_grounding(q: str, article_headline: str | None = None):
        return "", []

    monkeypatch.setattr(chat_router, "_run_grounding", empty_grounding)
    app = create_app()
    fake = FakeStreamingLLM()
    app.dependency_overrides[get_llm_provider] = lambda: fake
    client = TestClient(app)

    resp = client.post(
        "/api/assistant/chat",
        json={
            "tone": "executive_brief",
            "messages": [{"role": "user", "content": "Give me today's briefing"}],
        },
    )

    assert resp.status_code == 200
    events = _parse_sse_events(resp.text)
    assert events[-1] == {"type": "done"}
    assert "Strait of Hormuz" in fake.last_system_prompt
    assert "Executive Brief" in fake.last_system_prompt


def test_chat_error_emits_sse_error_event(monkeypatch: pytest.MonkeyPatch) -> None:
    async def empty_grounding(q: str, article_headline: str | None = None):
        return "", []

    monkeypatch.setattr(chat_router, "_run_grounding", empty_grounding)
    app = create_app()
    app.dependency_overrides[get_llm_provider] = lambda: FakeStreamingLLM(fail=True)
    client = TestClient(app)

    resp = client.post(
        "/api/assistant/chat",
        json={"tone": "eli5", "messages": [{"role": "user", "content": "Hello"}]},
    )

    assert resp.status_code == 200
    events = _parse_sse_events(resp.text)
    assert events == [{"type": "error", "message": "Gemini quota exceeded"}]


def test_extract_grounding_sources_deduplicates_urls() -> None:
    class Web:
        def __init__(self, title: str, uri: str) -> None:
            self.title = title
            self.uri = uri

    class Chunk:
        def __init__(self, title: str, uri: str) -> None:
            self.web = Web(title, uri)

    class Metadata:
        def __init__(self, chunks: list[Chunk]) -> None:
            self.grounding_chunks = chunks

    class Candidate:
        def __init__(self, chunks: list[Chunk]) -> None:
            self.grounding_metadata = Metadata(chunks)

    class Response:
        candidates = [
            Candidate([Chunk("Site A", "https://a.com"), Chunk("Dup A", "https://a.com"), Chunk("Site B", "https://b.com")])
        ]

    sources = extract_grounding_sources(Response())
    assert [(s.title, s.url) for s in sources] == [
        ("Site A", "https://a.com"),
        ("Site B", "https://b.com"),
    ]
