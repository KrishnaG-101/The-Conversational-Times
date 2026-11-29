from fastapi.testclient import TestClient

from app.main import create_app


def test_list_articles_returns_six_curated_stories() -> None:
    client = TestClient(create_app())

    response = client.get("/api/articles")

    assert response.status_code == 200
    items = response.json()
    assert len(items) == 6
    assert {item["category"] for item in items} == {"Tech & AI", "Markets", "World", "Politics"}


def test_list_articles_filters_by_category() -> None:
    client = TestClient(create_app())

    response = client.get("/api/articles", params={"category": "Markets"})

    assert response.status_code == 200
    items = response.json()
    assert len(items) == 2
    assert all(item["category"] == "Markets" for item in items)


def test_get_article_detail_and_missing_slug_404() -> None:
    client = TestClient(create_app())

    ok_resp = client.get("/api/articles/nvidia-ceo-jensen-huang-reinstatement-market-surge")
    assert ok_resp.status_code == 200
    detail = ok_resp.json()
    assert "classic_editorial:standard" in detail["cached_summaries"]
    assert len(detail["starter_questions"]) == 4

    missing_resp = client.get("/api/articles/does-not-exist")
    assert missing_resp.status_code == 404
