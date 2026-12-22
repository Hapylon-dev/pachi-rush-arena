"""Anonymous public ranking_entries access for PRA.

The client-submitted score is self-reported (not cryptographically verified).
Only the public Supabase publishable/anon key is accepted here.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, time, timedelta, timezone
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

PAGE_SIZE = 50

def is_service_role_key(key: str) -> bool:
    """Return True for Supabase secret keys and legacy service_role JWTs."""
    key = str(key or "").strip()
    if key.startswith("sb_secret_"):
        return True
    parts = key.split(".")
    if len(parts) != 3:
        return False
    import base64
    try:
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
    except Exception:
        return False
    return isinstance(payload, dict) and payload.get("role") == "service_role"



def is_service_role_key(key: str) -> bool:
    """Return True for Supabase secret keys and legacy service_role JWTs."""
    key = str(key or "").strip()
    if key.startswith("sb_secret_"):
        return True
    parts = key.split(".")
    if len(parts) != 3:
        return False
    import base64
    try:
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
    except Exception:
        return False
    return isinstance(payload, dict) and payload.get("role") == "service_role"


def _validate(url: str, key: str) -> tuple[str, str]:
    parsed = urlsplit(url.strip())
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or parsed.path not in ("", "/")):
        raise ValueError("Supabase URL must be a base HTTPS URL")
    key = key.strip()
    if not key or is_service_role_key(key):
        raise ValueError("A public Supabase key is required; secret/service_role keys are forbidden")
    return url.strip().rstrip("/"), key


def fetch_entries(url: str, key: str, page: int = 1, payout: int | None = None,
                  played_on: date | None = None, timeout: float = 8.0) -> dict[str, Any]:
    base, key = _validate(url, key)
    if isinstance(page, bool) or not isinstance(page, int) or page < 1:
        raise ValueError("Invalid page")
    params: dict[str, str] = {
        "select": "id,created_at,total_payout,total_spins,rush_hits",
        "order": "total_payout.desc,created_at.desc,id.asc",
        "limit": str(PAGE_SIZE),
        "offset": str((page - 1) * PAGE_SIZE),
    }
    if payout is not None:
        params["total_payout"] = f"eq.{int(payout)}"
    if played_on is not None:
        jst = timezone(timedelta(hours=9))
        start = datetime.combine(played_on, time.min, tzinfo=jst).astimezone(timezone.utc)
        end = start + timedelta(days=1)
        params["created_at"] = f"gte.{start.isoformat().replace('+00:00', 'Z')}"
        params["and"] = f"(created_at.lt.{end.isoformat().replace('+00:00', 'Z')})"
    start_row = (page - 1) * PAGE_SIZE
    req = Request(f"{base}/rest/v1/ranking_entries?{urlencode(params)}", headers={
        "apikey": key, "Authorization": f"Bearer {key}", "Accept": "application/json",
        "Prefer": "count=exact",
    })
    try:
        with urlopen(req, timeout=timeout) as response:
            rows = json.loads(response.read().decode("utf-8"))
            content_range = response.headers.get("Content-Range", "")
    except HTTPError as exc:
        try:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
        except Exception:
            detail = str(exc)
        raise RuntimeError(f"Supabase ranking read failed (HTTP {exc.code}): {detail}") from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(f"Supabase ranking connection failed: {getattr(exc, 'reason', str(exc))}") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("Supabase ranking response was not valid JSON") from exc
    if not isinstance(rows, list):
        raise RuntimeError("Unexpected Supabase response")
    match = re.search(r"/(\d+)$", content_range)
    total = int(match.group(1)) if match else len(rows)
    safe_rows = []
    for row_index, row in enumerate(rows):
        try:
            amount, initial_spins = int(row["total_payout"]), int(row["total_spins"])
            rush_hits = int(row["rush_hits"])
            created = datetime.fromisoformat(str(row["created_at"]).replace("Z", "+00:00"))
            if amount < 0 or initial_spins < 0 or rush_hits < 0:
                continue
            from .spec import get_rank
            safe_rows.append({"順位": f"{start_row + row_index + 1}位",
                              "総獲得出玉": f"{amount:,}発", "RANK": get_rank(amount),
                              "初当たり回転数": f"{initial_spins:,}回転",
                              "連チャン数": f"{rush_hits:,}連",
                              "プレイ日時": created.astimezone(timezone(timedelta(hours=9))).strftime("%Y/%m/%d %H:%M:%S")})
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
    return {"rows": safe_rows, "total": total, "page": page, "page_size": PAGE_SIZE}
