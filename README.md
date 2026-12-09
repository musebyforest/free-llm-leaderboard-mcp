# free-llm-leaderboard-mcp

mcp-name: io.github.musebyforest/free-llm-leaderboard-mcp

MCP server for the measured free-LLM-API leaderboard: which LLM providers
offer a genuinely free tier, their rate limits, context windows, tool
calling support, measured latency and agent-loop verdicts.

## Install / run

```bash
uvx free-llm-leaderboard-mcp
```

Claude Code:

```bash
claude mcp add free-llm-leaderboard -- uvx free-llm-leaderboard-mcp
```

Generic MCP client config (`mcpServers`):

```json
{
  "mcpServers": {
    "free-llm-leaderboard": {
      "command": "uvx",
      "args": ["free-llm-leaderboard-mcp"]
    }
  }
}
```

## Tools

| Tool | When to call | Inputs |
|---|---|---|
| `list_free_apis` | User asks which free LLM APIs exist, wants a free model for an agent, wants to compare free tiers, or asks for a ranked list of providers. | `status: str \| None` — `"verified"` or `"unverified"` (case-insensitive); `tool_calling_only: bool` — keep rows whose tool_calling starts with "yes"; `limit: int` — max rows (default 20) |
| `get_api_status` | User asks about one specific provider/model's free tier, limits, latency, or whether it is still free/verified. | `provider_or_model: str` — case-insensitive substring match on provider and model |

## Example

`list_free_apis()` returns:

```json
{
  "source": "live",
  "data_version": "2026-12-08",
  "last_verified_date": "2026-12-08",
  "count": 20,
  "apis": [
    {
      "rank": 1,
      "provider": "SubQ (Subquadratic)",
      "model": "subq-savant-1.4",
      "free_tier_summary": "Free to use until 2026-12-13 on SubQ's own API ...",
      "context_window": "4M tokens (4,194,304) — provider-claimed",
      "tool_calling": "yes (sea-measured 2/2)",
      "signup_requires": "email",
      "status": "verified",
      "official_source_url": "https://subq.ai/"
    }
  ]
}
```

`get_api_status("Z.AI")` returns the full row under `"api"` (or `"matches"`
when several rows match), including `rate_limits`,
`measured_latency_ms`, `agent_loop_verdict`, `last_verified_date`,
`status`, `notes`, and `official_source_url`. A miss returns
`{"error": "not_found", "query": ..., "available": ["Provider — model", ...]}`.

## Data source & caveats

- Primary source: `https://musebyforest.github.io/free-llm-leaderboard/data/free-llm-apis.json`
  (fetched live via urllib, 10s timeout, cached in memory for 1 hour).
- If the live fetch fails, a snapshot bundled inside the package is used
  and the response's `"source"` field is `"bundled_snapshot"` (vs `"live"`).
- This is a **measured** leaderboard: latencies and agent-loop verdicts are
  only populated where a provider was actually benchmarked — never
  estimated.
- **Free tiers change.** Always check `last_verified_date` and each row's
  `official_source_url` before relying on a row; a `"verified"` status only
  means the entry matched its official page at verification time.
- Every response includes `data_version` and `last_verified_date`.

## License

MIT — see [LICENSE](LICENSE).
