"""Smoke test the MCP endpoint end to end.

Usage: python scripts/smoke_mcp.py http://localhost:8080
"""

import asyncio
import json
import sys

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"


def text_of(result) -> str:
    parts = []
    for item in result.content:
        if getattr(item, "type", "") == "text":
            parts.append(item.text)
    return "\n".join(parts)


async def main() -> None:
    async with httpx.AsyncClient(base_url=BASE, timeout=30) as http:
        token_response = await http.post(
            "/api/eval/token",
            json={"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500},
        )
        token_response.raise_for_status()
        token = token_response.json()["token"]

    async with streamablehttp_client(f"{BASE}/mcp", headers={"Authorization": f"Bearer {token}"}) as (
        read,
        write,
        _,
    ):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("tools:", sorted(tool.name for tool in tools.tools))

            menu = await session.call_tool("get_menu", {"restaurant_id": "R001"})
            payload = json.loads(text_of(menu))
            print("menu:", payload["restaurant_name"], len(payload["dishes"]), "dishes")

            added = await session.call_tool("add_to_cart", {"dish_id": "D0001", "quantity": 2})
            print("cart after add:", text_of(added)[:160])

            preview = await session.call_tool("preview_order", {})
            preview_payload = json.loads(text_of(preview))
            print("preview total:", preview_payload["total"], "eta:", preview_payload["eta_minutes"])

            blocked = await session.call_tool("place_order", {"confirmation_id": "not-a-real-id"})
            print("place with bad id is_error:", blocked.isError)

            placed = await session.call_tool(
                "place_order", {"confirmation_id": preview_payload["confirmation_id"]}
            )
            order = json.loads(text_of(placed))
            print("placed:", order["order_id"], order["status"])

            tracked = await session.call_tool("track_order", {"order_id": order["order_id"]})
            print("tracked:", json.loads(text_of(tracked))["status"])


if __name__ == "__main__":
    asyncio.run(main())
