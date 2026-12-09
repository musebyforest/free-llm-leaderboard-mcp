"""MCP server exposing the free-llm-leaderboard dataset as tools.

Data source (primary, live):
    https://musebyforest.github.io/free-llm-leaderboard/data/free-llm-apis.json
Fallback: a bundled snapshot shipped inside this package.

The dataset is a *measured* leaderboard: latencies and agent-loop verdicts
are only present where a provider was actually benchmarked, never
estimated. Free tiers change; check `last_verified_date` and the
`official_source_url` of a row before relying on it.
"""

from __future__ import annotations

import json
import time
import urllib.request
from importlib import resources

import fastmcp

mcp = fastmcp.FastMCP("free-llm-leaderboard-mcp")

DATA_URL = (
    "https://musebyforest.github.io/free-llm-leaderboard/"
    "data/free-llm-apis.json"
)
CACHE_TTL_SECONDS = 3600
FETCH_TIMEOUT = 10

_cache: dict = {"at": 0.0, "data": None, "source": None}


def _snapshot() -> dict:
    text = (
        resources.files("free_llm_leaderboard_mcp.data")
        .joinpath("free-llm-apis.json")
        .read_text(encoding="utf-8")
    )
    return json.loads(text)


def load_data() -> dict:
    """Return {"data": <dataset>, "source": "live"|"bundled_snapshot"}.

    Live fetch via urllib (stdlib) with a 10s timeout; in-memory cache
    with a 3600s TTL. On any fetch/parse failure the bundled snapshot is
    used and source is marked "bundled_snapshot".
    """
    now = time.time()
    if _cache["data"] is not None and now - _cache["at"] < CACHE_TTL_SECONDS:
        return {"data": _cache["data"], "source": _cache["source"]}
    try:
        req = urllib.request.Request(
            DATA_URL, headers={"User-Agent": "free-llm-leaderboard-mcp/0.1.0"}
        )
        with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("rows"), list):
            raise ValueError("unexpected data shape")
        source = "live"
    except Exception:
        data = _snapshot()
        source = "bundled_snapshot"
    _cache.update({"at": now, "data": data, "source": source})
    return {"data": data, "source": source}


def _meta(payload: dict) -> dict:
    data = payload["data"]
    return {
        "source": payload["source"],
        "data_version": data.get("version"),
        "last_verified_date": data.get("last_verified_date"),
    }


def _truncate(text, limit: int = 200) -> str:
    text = text or ""
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


@mcp.tool
def list_free_apis(
    status: str | None = None,
    tool_calling_only: bool = False,
    limit: int = 20,
) -> dict:
    """Call this when the user asks which free LLM APIs exist, wants a free
    model for an agent, wants to compare free tiers, or asks for a list of
    providers with free access. Returns rows sorted by rank with
    free_tier_summary truncated to ~200 chars. `status` filters to
    "verified" or "unverified" (case-insensitive); `tool_calling_only`
    keeps rows whose tool_calling field starts with "yes". Data is a
    measured leaderboard — latencies/verdicts appear only where actually
    benchmarked, never estimated — and free tiers change, so check
    last_verified_date and each row's official_source_url before relying
    on it."""
    payload = load_data()
    rows = payload["data"].get("rows") or []

    if status is not None:
        valid = {"verified", "unverified"}
        if status.strip().lower() not in valid:
            return {
                "error": "invalid_status",
                "status": status,
                "valid_values": sorted(valid),
                "hint": "omit status, or pass 'verified' or 'unverified'",
            }
        wanted = status.strip().lower()
        rows = [r for r in rows if str(r.get("status", "")).lower() == wanted]

    if tool_calling_only:
        rows = [
            r for r in rows
            if str(r.get("tool_calling") or "").strip().lower().startswith("yes")
        ]

    rows = sorted(rows, key=lambda r: (r.get("rank") is None, r.get("rank") or 0))
    limit = max(0, min(int(limit), 200))
    apis = [
        {
            "rank": r.get("rank"),
            "provider": r.get("provider"),
            "model": r.get("model"),
            "free_tier_summary": _truncate(r.get("free_tier_summary"), 200),
            "context_window": r.get("context_window"),
            "tool_calling": r.get("tool_calling"),
            "signup_requires": r.get("signup_requires"),
            "status": r.get("status"),
            "official_source_url": r.get("official_source_url"),
        }
        for r in rows[:limit]
    ]
    out = _meta(payload)
    out.update({"count": len(apis), "apis": apis})
    return out


@mcp.tool
def get_api_status(provider_or_model: str) -> dict:
    """Call this when the user asks about one specific provider or model's
    free tier, rate limits, context window, whether it is still free, or
    whether it has been verified. Case-insensitive substring match against
    provider and model names. Returns the full row (including
    rate_limits, measured_latency_ms, agent_loop_verdict, notes) when
    exactly one row matches, a `matches` list when several do, or a
    not_found error listing available "Provider — model" pairs. Data is a
    measured leaderboard — check last_verified_date and the row's
    official_source_url before relying on it, since free tiers change."""
    payload = load_data()
    rows = payload["data"].get("rows") or []
    q = (provider_or_model or "").strip().lower()
    if not q:
        return {"error": "empty_query", "hint": "pass a provider or model name"}
    matches = [
        r for r in rows
        if q in str(r.get("provider") or "").lower()
        or q in str(r.get("model") or "").lower()
    ]
    out = _meta(payload)
    if len(matches) == 1:
        out["api"] = matches[0]
    elif matches:
        out["matches"] = matches
    else:
        return {
            "error": "not_found",
            "query": provider_or_model,
            "available": [
                f"{r.get('provider')} — {r.get('model')}" for r in rows
            ],
        }
    return out


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
