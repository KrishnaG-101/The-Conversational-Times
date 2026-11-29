import asyncio
from dataclasses import dataclass
from datetime import datetime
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
    "tell", "me", "give", "explain", "share", "know", "please", "thank",
    "thanks", "happened", "happening", "occurred", "today", "tonight",
    "latest", "recent", "recently", "current", "currently", "news",
}

TODAY_KEYWORDS = {"today", "tonight"}
RECENCY_KEYWORDS = {"latest", "recent", "recently", "current", "currently", "week", "month"}


@dataclass
class GroundedEvidence:
    """Single grounded web or news search result."""

    title: str
    url: str
    snippet: str
    published_at: str = ""
    origin: str = "web"


def build_search_query(
    user_query: str,
    article_headline: str | None = None,
    now: datetime | None = None,
) -> str:
    """Build a clean, deduplicated, date-aware search query from the user's question."""
    current = now or datetime.now()
    cleaned_q = re.sub(r"[^\w\s'-]", " ", user_query).strip()
    raw_words = cleaned_q.split()
    lower_words = {w.lower() for w in raw_words}

    q_words = [w for w in raw_words if w.lower() not in STOP_WORDS and len(w) > 1]
    if not q_words:
        q_words = raw_words

    anchor: list[str] = []
    if article_headline:
        headline_tokens = [
            w
            for w in re.sub(r"[^\w\s'-]", " ", article_headline).split()
            if w.lower() not in STOP_WORDS and len(w) > 1
        ]
        anchor = headline_tokens[:5]

    merged: list[str] = []
    seen_lower: set[str] = set()
    for token in anchor + q_words:
        low = token.lower()
        if low not in seen_lower:
            seen_lower.add(low)
            merged.append(token)

    if lower_words & TODAY_KEYWORDS:
        date_str = f"{current.strftime('%B')} {current.day} {current.year}"
        for part in date_str.split():
            if part.lower() not in seen_lower:
                seen_lower.add(part.lower())
                merged.append(part)
    elif lower_words & RECENCY_KEYWORDS:
        month_year = f"{current.strftime('%B')} {current.year}"
        for part in month_year.split():
            if part.lower() not in seen_lower:
                seen_lower.add(part.lower())
                merged.append(part)

    return " ".join(merged)[:160]


def _unwrap_redirect_url(raw_href: str) -> str:
    unescaped = html.unescape(raw_href).strip()
    if unescaped.startswith("//"):
        unescaped = "https:" + unescaped
    parsed = urllib.parse.urlparse(unescaped)
    qs = urllib.parse.parse_qs(parsed.query)
    for param in ("uddg", "url"):
        if param in qs and qs[param]:
            return qs[param][0]
    return unescaped


def parse_duckduckgo_lite(raw_html: str, limit: int = 5) -> list[GroundedEvidence]:
    """Extract clean title, destination URL, and snippet from DuckDuckGo Lite results."""
    link_matches = re.findall(
        r"""<a[^>]*href=["']([^"']+)["'][^>]*class=["']result-link["'][^>]*>(.*?)</a>""",
        raw_html,
        re.S,
    )
    if not link_matches:
        # Also support HTML endpoint attribute order (class before href) for resilience.
        link_matches = re.findall(
            r"""class=["']result__a["'][^>]*href=["']([^"']+)["'][^>]*>(.*?)</a>""",
            raw_html,
            re.S,
        )

    snippet_matches = re.findall(
        r"""class=["'](?:result-snippet|result__snippet)["'][^>]*>(.*?)</(?:td|a)>""",
        raw_html,
        re.S,
    )

    results: list[GroundedEvidence] = []
    for idx, (raw_href, raw_title) in enumerate(link_matches[:limit]):
        url = _unwrap_redirect_url(raw_href)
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


def parse_rss_news(
    raw_xml: str,
    origin: str = "News RSS",
    limit: int = 5,
) -> list[GroundedEvidence]:
    """Extract dated headlines, unwrapped URLs, and descriptions from RSS news feeds."""
    results: list[GroundedEvidence] = []
    try:
        root = ET.fromstring(raw_xml)
    except ET.ParseError:
        return results

    for item in root.findall(".//item")[:limit]:
        title = (item.findtext("title") or "").strip()
        raw_url = (item.findtext("link") or "").strip()
        url = _unwrap_redirect_url(raw_url)
        pub_date = (item.findtext("pubDate") or "").strip()
        raw_desc = item.findtext("description") or ""
        desc = " ".join(re.sub(r"<[^>]+>", " ", html.unescape(raw_desc)).split())
        if url and title:
            results.append(
                GroundedEvidence(
                    title=title,
                    url=url,
                    snippet=desc[:320],
                    published_at=pub_date,
                    origin=origin,
                )
            )
    return results


async def _fetch_all_sources(
    client: httpx.AsyncClient,
    query: str,
) -> tuple[list[GroundedEvidence], list[GroundedEvidence], list[GroundedEvidence]]:
    encoded_q = urllib.parse.quote(query)
    headers = {"User-Agent": "Mozilla/5.0"}

    bing_task = client.get(
        "https://www.bing.com/news/search",
        params={"q": query, "format": "rss"},
        headers=headers,
    )
    ddg_task = client.get(
        "https://lite.duckduckgo.com/lite/",
        params={"q": query},
        headers=headers,
    )
    gnews_task = client.get(
        f"https://news.google.com/rss/search?q={encoded_q}&hl=en",
        headers=headers,
    )

    bing_resp, ddg_resp, gnews_resp = await asyncio.gather(
        bing_task, ddg_task, gnews_task, return_exceptions=True
    )

    bing_items = (
        parse_rss_news(bing_resp.text, origin="Bing News", limit=4)
        if isinstance(bing_resp, httpx.Response) and bing_resp.status_code == 200
        else []
    )
    ddg_items = (
        parse_duckduckgo_lite(ddg_resp.text, limit=4)
        if isinstance(ddg_resp, httpx.Response) and ddg_resp.status_code == 200
        else []
    )
    gnews_items = (
        parse_rss_news(gnews_resp.text, origin="Google News", limit=3)
        if isinstance(gnews_resp, httpx.Response) and gnews_resp.status_code == 200
        else []
    )
    return bing_items, ddg_items, gnews_items


async def search_web_grounding(
    user_query: str,
    article_headline: str | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    limit: int = 6,
) -> tuple[list[GroundedEvidence], list[GroundingSource]]:
    """Run concurrent Bing News RSS + DuckDuckGo Lite + Google News RSS grounding."""
    query = build_search_query(user_query, article_headline=article_headline)
    if not query:
        return [], []

    async with httpx.AsyncClient(
        timeout=7.0, follow_redirects=True, transport=transport
    ) as client:
        bing_items, ddg_items, gnews_items = await _fetch_all_sources(client, query)

        # Retry once with top 4 keywords if both Bing News and DuckDuckGo returned nothing.
        if not bing_items and not ddg_items and len(query.split()) > 4:
            short_query = " ".join(query.split()[:4])
            bing_items, ddg_items, retry_gnews = await _fetch_all_sources(client, short_query)
            if not gnews_items:
                gnews_items = retry_gnews

    # Prioritize Bing News (dated + rich descriptions) and DuckDuckGo Lite, then Google News.
    combined = bing_items + ddg_items + gnews_items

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
    today_label = datetime.now().strftime("%B %d, %Y")
    lines = [
        f"CURRENT DATE: {today_label}",
        "LIVE WEB & NEWS GROUNDING RESULTS (verified real-time search):",
    ]
    for idx, ev in enumerate(evidence, start=1):
        meta = f" ({ev.published_at})" if ev.published_at else f" ({ev.origin})"
        lines.append(f"[{idx}] {ev.title}{meta}")
        if ev.snippet:
            lines.append(f"    Snippet: {ev.snippet}")
    return "\n".join(lines)
