"""Genie: the web agent. It talks to the same MCP tools the API exposes."""

import asyncio
import json
import os
from typing import AsyncIterator

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from ..config import settings
from .gemini import FALLBACK_MODEL, GeminiError, MODEL, stream_generate
from .prompts import SYSTEM_PROMPT

MAX_STEPS = 6


def trim_contents(contents: list[dict], keep: int = 16) -> list[dict]:
    """Keep recent turns, but never start in the middle of a tool exchange.

    Gemini rejects a function response that does not follow its function call, so the
    window has to start at a plain user message.
    """
    window = contents[-keep:]
    for index, part in enumerate(window):
        if part.get("role") == "user" and any("text" in piece for piece in part.get("parts", [])):
            return window[index:]
    # Nothing safe to anchor on: drop the history rather than send a broken sequence.
    return []

TOOL_SPECS = [
    {
        "name": "search_restaurants",
        "description": "Search restaurants in the user's city by cuisine, price, rating, delivery time or open status.",
        "parameters": {
            "type": "object",
            "properties": {
                "cuisine": {"type": "string", "description": "cuisine filter, e.g. Biryani"},
                "veg_only": {"type": "boolean"},
                "jain_only": {"type": "boolean", "description": "only Jain-friendly dishes"},
                "min_spice": {"type": "integer", "description": "only places with a dish at least this spicy, 1 to 5"},
                "max_price": {"type": "integer", "description": "highest dish price in rupees"},
                "min_rating": {"type": "number"},
                "max_eta": {"type": "integer", "description": "max delivery minutes"},
                "open_now": {"type": "boolean"},
            },
        },
    },
    {
        "name": "get_menu",
        "description": "Read a restaurant's menu.",
        "parameters": {
            "type": "object",
            "properties": {
                "restaurant_id": {"type": "string"},
                "veg_only": {"type": "boolean"},
                "jain_only": {"type": "boolean", "description": "only Jain-friendly dishes"},
                "max_price": {"type": "integer"},
            },
            "required": ["restaurant_id"],
        },
    },
    {
        "name": "add_to_cart",
        "description": "Add a dish to the cart. Refuses dishes that break the user's diet or allergens.",
        "parameters": {
            "type": "object",
            "properties": {"dish_id": {"type": "string"}, "quantity": {"type": "integer"}},
            "required": ["dish_id"],
        },
    },
    {"name": "view_cart", "description": "Show the current cart.", "parameters": {"type": "object", "properties": {}}},
    {
        "name": "preview_order",
        "description": "Price the cart and get a confirmation id. Nothing is ordered yet.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "place_order",
        "description": "Place the order. Needs the confirmation id from preview_order and the user's explicit yes.",
        "parameters": {
            "type": "object",
            "properties": {
                "confirmation_id": {"type": "string"},
                "confirm_high_value": {
                    "type": "boolean",
                    "description": "true only when the user agreed to a total above Rs 2000",
                },
            },
            "required": ["confirmation_id"],
        },
    },
    {
        "name": "track_order",
        "description": "Check an order's status.",
        "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]},
    },
    {
        "name": "cancel_order",
        "description": "Cancel an order that has not left the restaurant.",
        "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]},
    },
]


def _tool_text(result) -> str:
    parts = [item.text for item in result.content if getattr(item, "type", "") == "text"]
    return "\n".join(parts) if parts else ""


def _brief(tool_name: str, payload: dict) -> str:
    """One line for the tool trace the UI shows."""
    if tool_name == "search_restaurants":
        names = [r.get("name") for r in payload.get("restaurants", [])][:4]
        return f"{payload.get('count', 0)} restaurants: " + ", ".join(n for n in names if n)
    if tool_name == "get_menu":
        return f"{payload.get('restaurant_name', 'menu')}: {len(payload.get('dishes', []))} dishes"
    if tool_name in ("add_to_cart", "view_cart"):
        return f"{len(payload.get('items', []))} items, subtotal Rs {payload.get('subtotal', 0)}"
    if tool_name == "preview_order":
        return f"total Rs {payload.get('total', 0)}, {payload.get('eta_minutes', 0)} min"
    if tool_name == "place_order":
        return f"order {str(payload.get('order_id', ''))[:8]} {payload.get('status', '')}"
    if tool_name == "track_order":
        return f"{payload.get('status', '')}, {payload.get('minutes_remaining', 0)} min left"
    if tool_name == "cancel_order":
        return "cancelled" if payload.get("cancelled") else "not cancelled"
    return ""


async def run_turn(message: str, history: list[dict], token: str, base_url: str) -> AsyncIterator[dict]:
    """Run one chat turn, yielding events for the UI as they happen."""
    api_key = settings.gemini_api_key
    if not api_key:
        yield {"type": "error", "message": "The agent has no model key configured."}
        return

    contents = list(history)
    contents.append({"role": "user", "parts": [{"text": message}]})
    mcp_url = base_url.rstrip("/") + "/mcp"

    last_error: Exception | None = None
    for attempt in range(2):
        try:
            async for event in _run_with_session(mcp_url, token, contents, api_key):
                yield event
            return
        except Exception as exc:  # a cold instance can drop the first self-call
            last_error = exc
            if attempt == 0:
                await asyncio.sleep(1.5)
                continue
    raise last_error if last_error else RuntimeError("the agent could not reach its tools")


async def _run_with_session(mcp_url: str, token: str, contents: list[dict], api_key: str) -> AsyncIterator[dict]:
    async with streamablehttp_client(mcp_url, headers={"Authorization": f"Bearer {token}"}) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()

            for step in range(MAX_STEPS):
                payload = {
                    "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                    "contents": contents,
                    "tools": [{"functionDeclarations": TOOL_SPECS}],
                    "generationConfig": {"temperature": 0.4, "maxOutputTokens": 800},
                }
                calls: list[dict] = []
                text_parts: list[str] = []
                model_used = MODEL
                usage = {"prompt": 0, "output": 0, "total": 0}
                failure = None
                for attempt_model in (MODEL, MODEL, FALLBACK_MODEL):
                    try:
                        async for text, call in stream_generate(api_key, payload, model=attempt_model, usage=usage):
                            if text:
                                text_parts.append(text)
                                yield {"type": "token", "text": text}
                            if call:
                                calls.append(call)
                        failure = None
                        model_used = attempt_model
                        break
                    except GeminiError as exc:
                        failure = exc
                        continue
                if failure is not None:
                    yield {"type": "error", "message": f"The model is busy right now ({failure})."}
                    return

                if not calls:
                    contents.append({"role": "model", "parts": [{"text": "".join(text_parts)}]})
                    yield {
                        "type": "done",
                        "contents": trim_contents(contents, keep=24),
                        "model": model_used,
                        "usage": usage,
                        "tool_calls": sum(1 for part in contents if isinstance(part, dict) and part.get("role") == "model"),
                    }
                    return

                model_parts: list[dict] = []
                if text_parts:
                    model_parts.append({"text": "".join(text_parts)})
                model_parts.extend(calls)
                contents.append({"role": "model", "parts": model_parts})

                response_parts = []
                for part in calls:
                    call = part.get("functionCall", {})
                    name = call.get("name", "")
                    args = call.get("args") or {}
                    yield {"type": "tool_call", "name": name, "args": args}
                    try:
                        result = await session.call_tool(name, args)
                        raw = _tool_text(result)
                        if result.isError:
                            data = {"error": raw}
                            yield {"type": "tool_error", "name": name, "message": raw}
                        else:
                            data = json.loads(raw) if raw.strip().startswith("{") else {"result": raw}
                            yield {"type": "tool_result", "name": name, "summary": _brief(name, data), "data": data}
                    except Exception as exc:  # tool crashed
                        data = {"error": str(exc)}
                        yield {"type": "tool_error", "name": name, "message": str(exc)}
                    response_parts.append({"functionResponse": {"name": name, "response": data}})

                contents.append({"role": "user", "parts": response_parts})

    yield {"type": "error", "message": "That took more steps than I expected. Try asking in a simpler way."}
