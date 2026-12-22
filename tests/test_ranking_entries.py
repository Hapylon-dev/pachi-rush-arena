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



def test_legacy_service_role_jwt_is_rejected():
    import base64
    import pytest

    payload = base64.urlsafe_b64encode(json.dumps({"role": "service_role"}).encode()).decode().rstrip("=")
    token = f"eyJhbGciOiJub25lIn0.{payload}.signature"
    assert ranking_entries.is_service_role_key(token)
    with pytest.raises(ValueError):
        ranking_entries._validate("https://example.supabase.co", token)


def test_anon_jwt_is_not_misclassified_as_service_role():
    import base64

    payload = base64.urlsafe_b64encode(json.dumps({"role": "anon"}).encode()).decode().rstrip("=")
    token = f"eyJhbGciOiJub25lIn0.{payload}.signature"
    assert not ranking_entries.is_service_role_key(token)


def test_fetch_entries_supports_pages_beyond_ten_thousand(monkeypatch):
    seen = {}
    class EmptyResponse:
        headers = {"Content-Range": "500000-500049/500001"}
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self): return b"[]"
    def fake(request, timeout):
        seen["range"] = request.headers["Range"]
        return EmptyResponse()
    monkeypatch.setattr(ranking_entries, "urlopen", fake)
    result = ranking_entries.fetch_entries("https://example.supabase.co", "public-key", page=10001)
    assert seen["range"] == "500000-500049"
    assert result["page"] == 10001
