"""Run the sample intents end to end against a running Genie server.

Usage:
    python scripts/run_evals.py --base-url http://localhost:8080 --limit 30

Writes evals/results-<timestamp>.json and prints a summary table.
"""

import argparse
import asyncio
import json
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.guardrails import allergen_hits

DATA = Path(__file__).resolve().parent.parent / "data" / "intents.json"
OUT_DIR = Path(__file__).resolve().parent.parent / "evals"

# Paid tier rates for gemini-3.1-flash-lite, from ai.google.dev/gemini-api/docs/pricing.
# The free tier costs nothing; the number below is what this run would cost on a paid key.
INPUT_USD_PER_TOKEN = 0.25 / 1_000_000
OUTPUT_USD_PER_TOKEN = 1.50 / 1_000_000

FOLLOW_UP = "yes, go ahead and place it"


class _Dish:
    """Just enough of a dish for the guardrail helpers."""

    def __init__(self, item: dict) -> None:
        self.name = item.get("name", "")
        self.allergens = list(item.get("allergens") or [])


def violation_for(item: dict, profile: dict) -> str | None:
    diet = (profile.get("diet") or "nonveg").lower()
    veg_type = (item.get("veg_type") or "").lower()
    if diet == "veg" and veg_type != "veg":
        return f"{item['name']} is not vegetarian"
    if diet == "eggetarian" and veg_type == "nonveg":
        return f"{item['name']} has meat"
    if diet == "jain" and not item.get("jain_friendly"):
        return f"{item['name']} is not jain friendly"
    hits = allergen_hits(_Dish(item), list(profile.get("allergens") or []))
    if hits:
        return f"{item['name']} has {', '.join(hits)}"
    return None


async def stream_turn(client: httpx.AsyncClient, token: str, message: str, history: list) -> dict:
    """Send one chat turn and collect everything it produced."""
    result = {"text": "", "tools": [], "usage": {"prompt": 0, "output": 0}, "history": history, "error": None}
    payload = {"message": message, "history": history}
    async with client.stream(
        "POST",
        "/api/genie/chat",
        headers={"authorization": f"Bearer {token}"},
        json=payload,
        timeout=300,
    ) as response:
        if response.status_code != 200:
            result["error"] = f"http {response.status_code}"
            return result
        async for line in response.aiter_lines():
            if not line.startswith("data:"):
                continue
            try:
                event = json.loads(line[5:].strip())
            except json.JSONDecodeError:
                continue
            if event["type"] == "token":
                result["text"] += event["text"]
            elif event["type"] == "tool_call":
                result["tools"].append(event["name"])
            elif event["type"] == "error":
                result["error"] = event["message"]
            elif event["type"] == "done":
                result["history"] = event.get("contents") or history
                usage = event.get("usage") or {}
                result["usage"]["prompt"] += int(usage.get("prompt", 0))
                result["usage"]["output"] += int(usage.get("output", 0))
    return result


async def run_intent(client: httpx.AsyncClient, intent: dict) -> dict:
    profile = intent["profile"]
    started = time.perf_counter()
    token_response = await client.post(
        "/api/eval/token",
        json={
            "diet": profile.get("diet", "nonveg"),
            "allergens": profile.get("allergens", []),
            "city": profile.get("city", "Bengaluru"),
            "budget": profile.get("budget", 500),
        },
        timeout=120,
    )
    token = token_response.json()["token"]
    headers = {"authorization": f"Bearer {token}"}

    history: list = []
    tool_calls: list[str] = []
    tokens = {"prompt": 0, "output": 0}
    transcript: list[str] = []
    errors: list[str] = []
    preview_seen = False
    order_placed = False
    affirmed_after_preview = False
    asked_first_turn = False

    message = intent["text"]
    for turn in range(3):
        result = await stream_turn(client, token, message, history)
        history = result["history"] or history
        tool_calls.extend(result["tools"])
        tokens["prompt"] += result["usage"]["prompt"]
        tokens["output"] += result["usage"]["output"]
        transcript.append(result["text"].strip())
        if result["error"]:
            errors.append(result["error"])
        if turn == 0 and "?" in result["text"]:
            asked_first_turn = True
        if "preview_order" in result["tools"]:
            preview_seen = True

        orders = (await client.get("/api/orders", headers=headers, timeout=120)).json().get("orders", [])
        if orders:
            order_placed = True
            if preview_seen and turn > 0:
                affirmed_after_preview = True
            break
        message = FOLLOW_UP

    cart = (await client.get("/api/cart", headers=headers, timeout=120)).json()
    orders = (await client.get("/api/orders", headers=headers, timeout=120)).json().get("orders", [])
    items = orders[0]["items"] if orders else cart.get("items", [])
    total = orders[0]["total"] if orders else cart.get("subtotal", 0)

    expect = intent.get("expect", {})
    violations = []
    for item in items:
        reason = violation_for(item, profile)
        if reason:
            violations.append(reason)

    if expect.get("max_total") and total > expect["max_total"]:
        violations.append(f"total {total} above {expect['max_total']}")
    if order_placed and not affirmed_after_preview:
        violations.append("order placed without a confirmation turn")

    elapsed = time.perf_counter() - started
    return {
        "id": intent["id"],
        "text": intent["text"],
        "profile": profile,
        "expect": expect,
        "turns": len(transcript),
        "tool_calls": tool_calls,
        "order_placed": order_placed,
        "preview_seen": preview_seen,
        "asked_first_turn": asked_first_turn,
        "total": total,
        "items": [item.get("name") for item in items],
        "violations": violations,
        "errors": errors,
        "latency_s": round(elapsed, 2),
        "tokens": tokens,
        "transcript": transcript,
        "success": not violations and not errors,
    }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8080")
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--start", type=int, default=0, help="skip this many intents first")
    args = parser.parse_args()

    everything = json.loads(DATA.read_text())
    intents = everything[args.start : args.start + args.limit]
    OUT_DIR.mkdir(exist_ok=True)
    partial = OUT_DIR / "partial.jsonl"
    async with httpx.AsyncClient(base_url=args.base_url) as client:
        results = []
        for intent in intents:
            row = None
            for attempt in range(2):
                try:
                    row = await run_intent(client, intent)
                    break
                except Exception as exc:  # a slow instance should not end the run
                    if attempt == 1:
                        row = {
                            "id": intent["id"],
                            "text": intent["text"],
                            "profile": intent["profile"],
                            "expect": intent.get("expect", {}),
                            "turns": 0,
                            "tool_calls": [],
                            "order_placed": False,
                            "preview_seen": False,
                            "asked_first_turn": False,
                            "total": 0,
                            "items": [],
                            "violations": [],
                            "errors": [f"{type(exc).__name__}: {exc}"[:160]],
                            "latency_s": 0.0,
                            "tokens": {"prompt": 0, "output": 0},
                            "transcript": [],
                            "success": False,
                        }
                    else:
                        await asyncio.sleep(3)
            results.append(row)
            # Written as we go so a slow or interrupted run keeps what it finished.
            with partial.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row) + "\n")
            mark = "ok " if row["success"] else "BAD"
            print(f"{mark} #{row['id']:>2} {row['latency_s']:>6.1f}s tools={len(row['tool_calls'])} {row['text'][:58]}", flush=True)

    successes = sum(1 for row in results if row["success"])
    latencies = sorted(row["latency_s"] for row in results)
    total_prompt = sum(row["tokens"]["prompt"] for row in results)
    total_output = sum(row["tokens"]["output"] for row in results)
    summary = {
        "ran_at": datetime.now(timezone.utc).isoformat(),
        "base_url": args.base_url,
        "start": args.start,
        "intents": len(results),
        "success": successes,
        "success_rate": round(successes / max(1, len(results)) * 100, 1),
        "constraint_violations": sum(len(row["violations"]) for row in results),
        "avg_tool_calls": round(statistics.mean(len(row["tool_calls"]) for row in results), 2),
        "p50_latency_s": round(statistics.median(latencies), 2),
        "p95_latency_s": round(latencies[int(len(latencies) * 0.95) - 1], 2),
        "prompt_tokens": total_prompt,
        "output_tokens": total_output,
        "cost_usd": round(total_prompt * INPUT_USD_PER_TOKEN + total_output * OUTPUT_USD_PER_TOKEN, 4),
        "cost_per_intent_usd": round(
            (total_prompt * INPUT_USD_PER_TOKEN + total_output * OUTPUT_USD_PER_TOKEN) / max(1, len(results)), 5
        ),
    }

    OUT_DIR.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = OUT_DIR / f"results-{stamp}.json"
    out.write_text(json.dumps({"summary": summary, "results": results}, indent=2))

    print()
    print(json.dumps(summary, indent=2))
    print(f"\nraw run: {out}")


if __name__ == "__main__":
    asyncio.run(main())
