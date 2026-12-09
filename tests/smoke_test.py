"""Smoke test: start the server in-process via FastMCP's client and call
each tool once. Prints results.

Run:  python tests/smoke_test.py   (from the package root, with the
package installed editable in the venv)
"""

import asyncio
import json
import sys

from fastmcp import Client

from free_llm_leaderboard_mcp.server import mcp


async def main() -> int:
    async with Client(mcp) as client:
        tools = await client.list_tools()
        print("TOOLS:", sorted(t.name for t in tools))

        print("\n== list_free_apis() ==")
        r = await client.call_tool("list_free_apis", {})
        d = r.data
        print(f"source={d.get('source')} version={d.get('data_version')} "
              f"verified={d.get('last_verified_date')} count={d.get('count')}")
        for a in (d.get("apis") or [])[:3]:
            print(f"  #{a['rank']} {a['provider']} — {a['model']} "
                  f"[{a.get('status')}]")

        print("\n== list_free_apis(status='bogus') ==")
        r = await client.call_tool(
            "list_free_apis", {"status": "bogus"})
        print(json.dumps(r.data, ensure_ascii=False)[:300])

        print("\n== get_api_status('Z.AI') ==")
        r = await client.call_tool("get_api_status", {"provider_or_model": "Z.AI"})
        d = r.data
        if "api" in d:
            row = d["api"]
            print(f"source={d.get('source')} version={d.get('data_version')}")
            print(f"  {row.get('provider')} — {row.get('model')}")
            print(f"  status={row.get('status')} ctx={row.get('context_window')}")
        elif "matches" in d:
            print(f"{len(d['matches'])} matches")
            for row in d["matches"][:5]:
                print(f"  {row.get('provider')} — {row.get('model')}")
        else:
            print(json.dumps(d, ensure_ascii=False)[:400])

        print("\n== get_api_status('no-such-provider-xyz') ==")
        r = await client.call_tool(
            "get_api_status", {"provider_or_model": "no-such-provider-xyz"})
        print(json.dumps(r.data, ensure_ascii=False)[:400])
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
