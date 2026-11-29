import httpx
import pytest

from app.services.grounding import (
    build_search_query,
    format_grounding_context,
    parse_duckduckgo_html,
    parse_google_news_rss,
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


def test_parse_duckduckgo_html_unwraps_uddg_urls() -> None:
    sample_html = """
    <div class="result">
      <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Freuters.com%2Fnvidia">Reuters <b>NVIDIA</b> Report</a>
      <a class="result__snippet">Trump intervened to reinstate Jensen Huang.</a>
    </div>
    """
    items = parse_duckduckgo_html(sample_html)
    assert len(items) == 1
    assert items[0].url == "https://reuters.com/nvidia"
    assert items[0].title == "Reuters NVIDIA Report"
    assert "Trump intervened" in items[0].snippet


def test_parse_google_news_rss_extracts_dated_items() -> None:
    sample_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0"><channel>
      <item>
        <title>Trump sealed deal for Nvidia to rehire Jensen Huang - CNBC</title>
        <link>https://cnbc.com/nvidia-deal</link>
        <pubDate>Mon, 23 Nov 2026 15:08:28 GMT</pubDate>
        <description>&lt;a href="https://cnbc.com"&gt;CNBC&lt;/a&gt; Details on the deal.</description>
      </item>
    </channel></rss>"""
    items = parse_google_news_rss(sample_xml)
    assert len(items) == 1
    assert items[0].url == "https://cnbc.com/nvidia-deal"
    assert items[0].published_at == "Mon, 23 Nov 2026 15:08:28 GMT"
    assert "Details on the deal" in items[0].snippet


@pytest.mark.anyio
async def test_search_web_grounding_merges_and_deduplicates() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "duckduckgo.com" in str(request.url):
            return httpx.Response(
                200,
                text='<a class="result__a" href="https://reuters.com/story">Reuters Story</a><a class="result__snippet">Snippet 1</a>',
            )
        return httpx.Response(
            200,
            text="""<?xml version="1.0"?><rss version="2.0"><channel>
            <item><title>Reuters Story</title><link>https://reuters.com/story</link><pubDate>Tue, 24 Nov 2026</pubDate><description>Dup</description></item>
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
