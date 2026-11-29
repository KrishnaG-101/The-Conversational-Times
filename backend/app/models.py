from enum import Enum
from typing import Literal
from pydantic import BaseModel, Field


class Tone(str, Enum):
    CLASSIC_EDITORIAL = "classic_editorial"
    GEN_Z = "gen_z"
    EXECUTIVE_BRIEF = "executive_brief"
    ELI5 = "eli5"


class Length(str, Enum):
    QUICK = "quick"
    STANDARD = "standard"
    DEEP_DIVE = "deep_dive"


class ArticleSummaryItem(BaseModel):
    """Lightweight story card representation returned by list endpoints."""

    id: str
    slug: str
    category: Literal["Tech & AI", "Markets", "World", "Politics"]
    headline: str
    hook: str
    published_at: str
    byline: str = "AI Editorial Desk"
    starter_questions: list[str] = Field(default_factory=list)


class Article(ArticleSummaryItem):
    """Full curated article model including grounding context and cached summaries."""

    source_context: str
    cached_summaries: dict[str, str] = Field(default_factory=dict)


class ArticleDetailResponse(ArticleSummaryItem):
    """Article detail payload sent to the frontend (omitting raw internal prompt notes if desired)."""

    cached_summaries: dict[str, str] = Field(default_factory=dict)


class SummarizeRequest(BaseModel):
    tone: Tone = Tone.CLASSIC_EDITORIAL
    length: Length = Length.STANDARD


class SummarizeResponse(BaseModel):
    slug: str
    tone: Tone
    length: Length
    summary: str
    cached: bool
    fallback: bool = False


class GroundingSource(BaseModel):
    title: str
    url: str


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1)
    tone: Tone = Tone.CLASSIC_EDITORIAL


class HealthResponse(BaseModel):
    status: str
    gemini_configured: bool
    model: str
    fallback_configured: bool = False
    fallback_model: str | None = None
