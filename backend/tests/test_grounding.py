from datetime import datetime

import httpx
import pytest

from app.services.grounding import (
    build_search_query,
    format_grounding_context,
    parse_duckduckgo_lite,
    parse_rss_news,
    search_web_grounding,
)


def test_build_search_query_resolves_pronouns_against_headline() -> None:
    query = build_search_query(
        "When was Donald Trump notified of this?",
        article_headline="NVIDIA's Historic CEO Whiplash: Jensen Huang Reinstated After Board Drama",
    )
    assert "NVIDIA" in query
    assert "Jensen" in query
    assert "Donald" in query
    assert "Trump" in query
    assert "notified" in query


def test_build_search_query_strips_filler_dedups_and_adds_today_date() -> None:
    query = build_search_query(
        "Tell me about one indore run indore which happened today in indore.",
        now=datetime(2026, 11, 29),
    )
    assert query == "one indore run November 29 2026"


def test_parse_duckduckgo_lite_unwraps_uddg_urls() -> None:
    sample_html = """
    <table>
      <tr><td><a rel="nofollow" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Foneindorerunindore.com%2F" class='result-link'>One Indore Run Indore 2.0</a></td></tr>
      <tr><td class='result-snippet'>25,000 runners expected on Nov 29.</td></tr>
    </table>
    """
    items = parse_duckduckgo_lite(sample_html)
    assert len(items) == 1
    assert items[0].url == "https://oneindorerunindore.com/"
    assert items[0].title == "One Indore Run Indore 2.0"
    assert "25,000 runners" in items[0].snippet


def test_parse_rss_news_extracts_dated_items_and_unwraps_bing_url() -> None:
    sample_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0"><channel>
      <item>
        <title>Indore Marathon Draws 20,000 People</title>
        <link>https://www.bing.com/news/apiclick.aspx?ref=FexRss&amp;url=https%3a%2f%2ffreepressjournal.in%2findore-run</link>
        <pubDate>Sat, 28 Nov 2026 16:00:00 GMT</pubDate>
        <description>Mayor Pushyamitra Bhargava joined runners in Indore.</description>
      </item>
    </channel></rss>"""
    items = parse_rss_news(sample_xml, origin="Bing News")
    assert len(items) == 1
    assert items[0].url == "https://freepressjournal.in/indore-run"
    assert items[0].published_at == "Sat, 28 Nov 2026 16:00:00 GMT"
    assert items[0].origin == "Bing News"
    assert "Mayor Pushyamitra Bhargava" in items[0].snippet


@pytest.mark.anyio
async def test_search_web_grounding_merges_and_deduplicates() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "bing.com" in url:
            return httpx.Response(
                200,
                text="""<?xml version="1.0"?><rss version="2.0"><channel>
                <item><title>Reuters Story</title><link>https://reuters.com/story</link><pubDate>Tue, 24 Nov 2026</pubDate><description>Bing desc</description></item>
                </channel></rss>""",
            )
        if "duckduckgo.com" in url:
            return httpx.Response(
                200,
                text='<a href="https://reuters.com/story" class="result-link">Reuters Story</a><td class="result-snippet">Snippet 1</td>',
            )
        return httpx.Response(
            200,
            text="""<?xml version="1.0"?><rss version="2.0"><channel>
            <item><title>CNBC Story</title><link>https://cnbc.com/story</link><pubDate>Mon, 23 Nov 2026</pubDate><description>Deal details</description></item>
            </channel></rss>""",
        )

    evidence, sources = await search_web_grounding(
        "What deal did Trump make?",
        article_headline="NVIDIA Jensen Huang Reinstated",
        transport=httpx.MockTransport(handler),
    )

    assert len(evidence) == 2
    assert [s.url for s in sources] == [
        "https://reuters.com/story",
        "https://cnbc.com/story",
    ]
    formatted = format_grounding_context(evidence)
    assert "[1] Reuters Story" in formatted
    assert "[2] CNBC Story" in formatted
