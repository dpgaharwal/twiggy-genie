"""Thin Gemini client: one streaming call, tools included."""

import json
import os

import httpx

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite")
BASE_URL = "https://generativelanguage.googleapis.com/v1beta"


class GeminiError(RuntimeError):
    pass


async def stream_generate(api_key: str, payload: dict, model: str | None = None):
    """Yield (text_delta, function_call) tuples from one streamed generation."""
    chosen = model or MODEL
    url = f"{BASE_URL}/models/{chosen}:streamGenerateContent?alt=sse"
    async with httpx.AsyncClient(timeout=120) as client:
        async with client.stream(
            "POST",
            url,
            headers={"x-goog-api-key": api_key, "content-type": "application/json"},
            json=payload,
        ) as response:
            if response.status_code >= 400:
                body = await response.aread()
                message = body.decode("utf-8", "ignore")[:400]
                raise GeminiError(f"{response.status_code}: {message}")
            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue
                raw = line[5:].strip()
                if not raw or raw == "[DONE]":
                    continue
                try:
                    chunk = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                for candidate in chunk.get("candidates", []):
                    for part in candidate.get("content", {}).get("parts", []):
                        if part.get("text"):
                            yield part["text"], None
                        if "functionCall" in part:
                            # Gemini 3 signs function calls; the whole part has to go back.
                            yield None, part
