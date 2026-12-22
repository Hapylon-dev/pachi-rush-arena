import json
from datetime import date
from src import ranking_entries


class FakeResponse:
    headers = {"Content-Range": "0-49/1"}
    def __enter__(self): return self
    def __exit__(self, *_): return False
    def read(self):
        return json.dumps([{"id": "x", "total_payout": 9750, "total_spins": 162,
                           "created_at": "2026-12-19T06:22:00Z", "rush_hits": 12}]).encode()


def test_fetch_entries_uses_public_key_and_formats_rank(monkeypatch):
    seen = {}
    def fake(request, timeout):
        seen["url"] = request.full_url
        seen["headers"] = request.headers
        return FakeResponse()
    monkeypatch.setattr(ranking_entries, "urlopen", fake)
    result = ranking_entries.fetch_entries("https://example.supabase.co", "public-key")
    assert result["total"] == 1
    assert list(result["rows"][0]) == ["順位", "総獲得出玉", "RANK", "初当たり回転数", "連チャン数", "プレイ日時"]
    assert result["rows"][0]["総獲得出玉"] == "9,750発"
    assert result["rows"][0]["初当たり回転数"] == "162回転"
    assert result["rows"][0]["連チャン数"] == "12連"
    assert result["rows"][0]["プレイ日時"] == "2026/12/19 15:22:00"
    assert "ranking_entries" in seen["url"]
    assert seen["headers"]["Apikey"] == "public-key"


def test_date_filter_uses_japan_calendar_day(monkeypatch):
    seen = {}
    def fake(request, timeout):
        seen["url"] = request.full_url
        return FakeResponse()
    monkeypatch.setattr(ranking_entries, "urlopen", fake)
    ranking_entries.fetch_entries("https://example.supabase.co", "public-key", played_on=date(2026, 12, 19))
    from urllib.parse import parse_qs, urlsplit
    query = parse_qs(urlsplit(seen["url"]).query)
    assert query["created_at"] == ["gte.2026-12-18T15:00:00Z"]
    assert query["and"] == ["(created_at.lt.2026-12-19T15:00:00Z)"]


def test_secret_keys_are_rejected():
    import pytest
    with pytest.raises(ValueError):
        ranking_entries.fetch_entries("https://example.supabase.co", "sb_secret_not-for-client")


def test_page_two_uses_offset_without_range_header(monkeypatch):
    from urllib.parse import parse_qs, urlsplit

    seen = {}
    class PageTwoResponse:
        headers = {"Content-Range": "50-50/51"}
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self):
            return json.dumps([{"id": "last", "total_payout": 300, "total_spins": 20,
                                "created_at": "2026-12-20T00:00:00Z", "rush_hits": 1}]).encode()

    def fake(request, timeout):
        seen["url"] = request.full_url
        seen["headers"] = request.headers
        return PageTwoResponse()

    monkeypatch.setattr(ranking_entries, "urlopen", fake)
    result = ranking_entries.fetch_entries("https://example.supabase.co", "public-key", page=2)
    query = parse_qs(urlsplit(seen["url"]).query)
    assert query["offset"] == ["50"]
    assert query["limit"] == ["50"]
    assert "Range" not in seen["headers"]
    assert result["total"] == 51
    assert result["rows"][0]["順位"] == "51位"


def test_high_ranking_pages_101_250_and_1075_are_addressed_correctly(monkeypatch):
    from urllib.parse import parse_qs, urlsplit

    for page, expected_offset, row_count, expected_first, expected_last in [
        (3, 100, 50, 101, 150),
        (5, 200, 50, 201, 250),
        (22, 1050, 25, 1051, 1075),
    ]:
        seen = {}
        rows = [
            {"id": str(expected_offset + i + 1), "total_payout": 3000 + i,
             "total_spins": 20 + i, "created_at": "2026-12-20T00:00:00Z",
             "rush_hits": i}
            for i in range(row_count)
        ]

        class PagedResponse:
            headers = {"Content-Range": f"{expected_offset}-{expected_offset + row_count - 1}/1075"}
            def __enter__(self): return self
            def __exit__(self, *_): return False
            def read(self): return json.dumps(rows).encode()

        def fake(request, timeout):
            seen["url"] = request.full_url
            return PagedResponse()

        monkeypatch.setattr(ranking_entries, "urlopen", fake)
        result = ranking_entries.fetch_entries(
            "https://example.supabase.co", "public-key", page=page
        )
        query = parse_qs(urlsplit(seen["url"]).query)
        assert query["offset"] == [str(expected_offset)]
        assert query["limit"] == ["50"]
        assert len(result["rows"]) == row_count
        assert result["rows"][0]["順位"] == f"{expected_first}位"
        assert result["rows"][-1]["順位"] == f"{expected_last}位"
        assert result["total"] == 1075


def test_page_count_has_no_10000_page_cap(monkeypatch):
    from urllib.parse import parse_qs, urlsplit

    seen = {}
    class FarPageResponse:
        headers = {"Content-Range": "500000-500000/1000000"}
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self):
            return json.dumps([{"id": "far", "total_payout": 300, "total_spins": 80,
                                "created_at": "2026-12-20T00:00:00Z", "rush_hits": 0}]).encode()

    def fake(request, timeout):
        seen["url"] = request.full_url
        return FarPageResponse()

    monkeypatch.setattr(ranking_entries, "urlopen", fake)
    result = ranking_entries.fetch_entries(
        "https://example.supabase.co", "public-key", page=10001
    )
    query = parse_qs(urlsplit(seen["url"]).query)
    assert query["offset"] == ["500000"]
    assert result["rows"][0]["順位"] == "500001位"
    assert result["total"] == 1000000


def test_page_200_for_10000_entries(monkeypatch):
    from urllib.parse import parse_qs, urlsplit

    seen = {}
    class Page200Response:
        headers = {"Content-Range": "9950-9999/10000"}
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self):
            return json.dumps([
                {"id": str(i), "total_payout": 300, "total_spins": 49,
                 "created_at": "2026-12-20T00:00:00Z", "rush_hits": 0}
                for i in range(50)
            ]).encode()

    def fake(request, timeout):
        seen["url"] = request.full_url
        return Page200Response()

    monkeypatch.setattr(ranking_entries, "urlopen", fake)
    result = ranking_entries.fetch_entries(
        "https://example.supabase.co", "public-key", page=200
    )
    query = parse_qs(urlsplit(seen["url"]).query)
    assert query["offset"] == ["9950"]
    assert len(result["rows"]) == 50
    assert result["rows"][0]["順位"] == "9951位"
    assert result["rows"][-1]["順位"] == "10000位"


def test_is_service_role_key_detects_secret_and_legacy_jwt():
    import base64
    payload = base64.urlsafe_b64encode(
        json.dumps({"role": "service_role"}).encode()
    ).decode().rstrip("=")
    token = "header." + payload + ".signature"
    assert ranking_entries.is_service_role_key("sb_secret_example")
    assert ranking_entries.is_service_role_key(token)
    assert not ranking_entries.is_service_role_key("public-anon-key")


def test_legacy_service_role_jwt_is_rejected():
    import base64
    import pytest
    payload = base64.urlsafe_b64encode(
        json.dumps({"role": "service_role"}).encode()
    ).decode().rstrip("=")
    token = "header." + payload + ".signature"
    with pytest.raises(ValueError, match="service_role"):
        ranking_entries.fetch_entries("https://example.supabase.co", token)
