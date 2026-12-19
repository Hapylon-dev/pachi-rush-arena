"""Read-only, paginated Supabase access for administrator-verified PRA scores."""

from __future__ import annotations

import base64
import binascii
import json
import re
from datetime import datetime
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from .spec import get_rank

PAGE_SIZE = 50
MAX_PAGE = 10_000


def _verify_public_key(key: str) -> None:
    if not key:
        raise ValueError("Supabase anon key is required")
    if key.startswith("sb_secret_"):
        raise ValueError("A secret key cannot be used for public ranking reads")
    jwt_parts = key.split(".")
    if len(jwt_parts) == 3:
        try:
            padded_payload = jwt_parts[1] + "=" * (-len(jwt_parts[1]) % 4)
            claims = json.loads(base64.urlsafe_b64decode(padded_payload.encode("ascii")))
        except (ValueError, UnicodeError, binascii.Error, json.JSONDecodeError):
            claims = {}
        if isinstance(claims, dict) and claims.get("role") == "service_role":
            raise ValueError("The service_role key is not permitted")


def _format_played_at(value: Any) -> str:
    if not isinstance(value, str):
        return "日時不明"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=ZoneInfo("UTC"))
        return parsed.astimezone(ZoneInfo("Asia/Tokyo")).strftime("%Y年%m月%d日 %H:%M JST")
    except (ValueError, OverflowError):
        return value[:40]


def fetch_verified_rankings(
    supabase_url: str,
    anon_key: str,
    page: int = 1,
    timeout: float = 5.0,
) -> dict[str, Any]:
    """Fetch at most 50 verified rows and exact count; this module never writes."""
    if isinstance(page, bool):
        raise ValueError("Page must be a positive integer")
    if isinstance(page, str) and page.strip().isdecimal():
        page = int(page.strip())
    elif not isinstance(page, int):
        raise ValueError("Page must be a positive integer")
    if page < 1 or page > MAX_PAGE:
        raise ValueError(f"Page must be between 1 and {MAX_PAGE}")

    raw_url = supabase_url.strip()
    parsed = urlsplit(raw_url)
    if (
        not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
        or (parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1"})
    ):
        raise ValueError("Supabase URL must be a base HTTPS URL")
    key = anon_key.strip()
    _verify_public_key(key)

    start = (page - 1) * PAGE_SIZE
    end = start + PAGE_SIZE - 1
    query = urlencode(
        {
            "select": "total_payout,initial_spins,rush_hits,played_at,verification_status",
            "verification_status": "eq.verified",
            "order": "total_payout.desc,played_at.asc,id.asc",
            "limit": str(PAGE_SIZE),
        }
    )
    endpoint = f"{raw_url.rstrip('/')}/rest/v1/rankings?{query}"
    request = Request(
        endpoint,
        headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "Range-Unit": "items",
            "Range": f"{start}-{end}",
            "Prefer": "count=exact",
        },
        method="GET",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
            content_range = response.headers.get("Content-Range", "")
    except (HTTPError, URLError, TimeoutError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("Supabase read request failed") from exc

    if not isinstance(payload, list):
        raise RuntimeError("Unexpected Supabase response")
    match = re.search(r"/(\d+)$", content_range)
    if not match:
        raise RuntimeError("Supabase did not return an exact ranking count")
    if len(payload) > PAGE_SIZE:
        raise RuntimeError("Supabase returned more than the requested page size")
    total = int(match.group(1))

    rows: list[dict[str, Any]] = []
    for row_index, row in enumerate(payload):
        if not isinstance(row, dict) or row.get("verification_status") != "verified":
            continue
        payout = row.get("total_payout")
        initial_spins = row.get("initial_spins")
        rush_hits = row.get("rush_hits")
        played_at = row.get("played_at")
        if any(isinstance(v, bool) or not isinstance(v, int) for v in (payout, initial_spins, rush_hits)):
            continue
        if payout < 0 or initial_spins < 1 or rush_hits < 0:
            continue
        if not isinstance(played_at, str) or not played_at.strip():
            continue
        rows.append(
            {
                "順位": f"{start + row_index + 1}位",
                "総獲得出玉": f"{payout:,}発",
                "RANK": get_rank(payout),
                "初当たり回転数": f"{initial_spins:,}回転",
                "連チャン数": f"{rush_hits:,}連",
                "プレイ日時": _format_played_at(played_at),
            }
        )
    return {"rows": rows, "total": total, "page": page, "page_size": PAGE_SIZE}
