import asyncio
from dataclasses import dataclass
import html
import re
import urllib.parse
import xml.etree.ElementTree as ET

import httpx

from app.models import GroundingSource


STOP_WORDS = {
    "what", "when", "where", "who", "whom", "whose", "why", "how", "which",
    "was", "were", "is", "are", "am", "be", "been", "being", "did", "do",
    "does", "has", "have", "had", "will", "would", "could", "should", "can",
    "the", "a", "an", "of", "in", "on", "at", "to", "for", "with", "about",
    "this", "that", "these", "those", "it", "its", "they", "them", "their",
    "and", "or", "but", "if", "not", "so", "by", "from", "as", "into",
}


@dataclass
class GroundedEvidence:
    """Single grounded web or news search result."""

    title: str
    url: str
    snippet: str
    published_at: str = ""
    origin: str = "web"


def build_search_query(user_query: str, article_headline: str | None = None) -> str:
    """Resolve pronouns/context by combining key headline entities with the user's question."""
    cleaned_q = re.sub(r"[^\w\s'-]", " ", user_query).strip()
    if not article_headline:
        return cleaned_q[:160]

    q_words = [w for w in cleaned_q.split() if w.lower() not in STOP_WORDS]
    headline_tokens = [
        w
        for w in re.sub(r"[^\w\s'-]", " ", article_headline).split()
        if w.lower() not in STOP_WORDS and len(w) > 1
    ]
    # Take up to 5 anchor keywords from the headline + meaningful query keywords
    anchor = headline_tokens[:5]
    merged: list[str] = []
    seen_lower: set[str] = set()
    for token in anchor + q_words:
        low = token.lower()
        if low not in seen_lower:
            seen_lower.add(low)
            merged.append(token)
    return " ".join(merged)[:160]


def _unwrap_ddg_url(raw_href: str) -> str:
    unescaped = html.unescape(raw_href).strip()
    if unescaped.startswith("//"):
        unescaped = "https:" + unescaped
    parsed = urllib.parse.urlparse(unescaped)
    qs = urllib.parse.parse_qs(parsed.query)
    if "uddg" in qs and qs["uddg"]:
        return qs["uddg"][0]
    return unescaped


def parse_duckduckgo_html(raw_html: str, limit: int = 5) -> list[GroundedEvidence]:
    """Extract clean title, destination URL, and snippet from DuckDuckGo HTML results."""
    title_matches = re.findall(
        r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        raw_html,
        re.S,
    )
    snippet_matches = re.findall(
        r'class="result__snippet"[^>]*>(.*?)</a>',
        raw_html,
        re.S,
    )
    results: list[GroundedEvidence] = []
    for idx, (raw_href, raw_title) in enumerate(title_matches[:limit]):
        url = _unwrap_ddg_url(raw_href)
        title = " ".join(re.sub(r"<[^>]+>", "", html.unescape(raw_title)).split())
        raw_snip = snippet_matches[idx] if idx < len(snippet_matches) else ""
        snippet = " ".join(re.sub(r"<[^>]+>", "", html.unescape(raw_snip)).split())
        if url and title:
            results.append(
                GroundedEvidence(
                    title=title,
                    url=url,
                    snippet=snippet,
                    origin="DuckDuckGo Web",
                )
            )
    return results


def parse_google_news_rss(raw_xml: str, limit: int = 5) -> list[GroundedEvidence]:
    """Extract dated headlines, links, and descriptions from Google News RSS."""
    results: list[GroundedEvidence] = []
    try:
        root = ET.fromstring(raw_xml)
    except ET.ParseError:
        return results

    for item in root.findall(".//item")[:limit]:
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        raw_desc = item.findtext("description") or ""
        desc = " ".join(re.sub(r"<[^>]+>", " ", html.unescape(raw_desc)).split())
        if url and title:
            results.append(
                GroundedEvidence(
                    title=title,
                    url=url,
                    snippet=desc[:260],
                    published_at=pub_date,
                    origin="Google News",
                )
            )
    return results


async def search_web_grounding(
    user_query: str,
    article_headline: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    limit: int = 6,
) -> tuple[list[GroundedEvidence], list[GroundingSource]]:
    """Run concurrent DuckDuckGo Web + Google News RSS grounding searches."""
    query = build_search_query(user_query, article_headline=article_headline)
    if not query:
        return [], []

    encoded_q = urllib.parse.quote(query)
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

    async with httpx.AsyncClient(
        timeout=6.0, follow_redirects=True, transport=transport
    ) as client:
        ddg_task = client.get(
            "https://html.duckduckgo.com/html/",
            params={"q": query},
            headers=headers,
        )
        news_task = client.get(
            f"https://news.google.com/rss/search?q={encoded_q}&hl=en-US&gl=US&ceid=US:en",
            headers=headers,
        )
        ddg_resp, news_resp = await asyncio.gather(
            ddg_task, news_task, return_exceptions=True
        )

    combined: list[GroundedEvidence] = []
    if isinstance(ddg_resp, httpx.Response) and ddg_resp.is_success:
        combined.extend(parse_duckduckgo_html(ddg_resp.text, limit=4))
    if isinstance(news_resp, httpx.Response) and news_resp.is_success:
        combined.extend(parse_google_news_rss(news_resp.text, limit=4))

    deduped: list[GroundedEvidence] = []
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()
    for ev in combined:
        norm_title = ev.title.lower()
        if ev.url in seen_urls or norm_title in seen_titles:
            continue
        seen_urls.add(ev.url)
        seen_titles.add(norm_title)
        deduped.append(ev)
        if len(deduped) >= limit:
            break

    sources = [GroundingSource(title=ev.title, url=ev.url) for ev in deduped]
    return deduped, sources


def format_grounding_context(evidence: list[GroundedEvidence]) -> str:
    """Format grounded web & news evidence into numbered citation blocks for the LLM."""
    if not evidence:
        return ""
    lines = ["LIVE WEB & NEWS GROUNDING RESULTS (verified real-time search):"]
    for idx, ev in enumerate(evidence, start=1):
        meta = f" ({ev.published_at})" if ev.published_at else f" ({ev.origin})"
        lines.append(f"[{idx}] {ev.title}{meta}")
        if ev.snippet:
            lines.append(f"    Snippet: {ev.snippet}")
    return "\n".join(lines)
