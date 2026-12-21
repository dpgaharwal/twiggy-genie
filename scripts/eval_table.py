"""Turn the newest eval run into the markdown that goes in the README."""

import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "evals"


def load_rows() -> list[dict]:
    runs = sorted(OUT.glob("results-*.json"))
    if runs:
        return json.loads(runs[-1].read_text())["results"]
    partial = OUT / "partial.jsonl"
    if partial.exists():
        return [json.loads(line) for line in partial.read_text().splitlines() if line.strip()]
    raise SystemExit("no eval output found")


def main() -> None:
    rows = load_rows()
    successes = sum(1 for row in rows if row["success"])
    latencies = sorted(row["latency_s"] for row in rows)
    prompt = sum(row["tokens"]["prompt"] for row in rows)
    output = sum(row["tokens"]["output"] for row in rows)
    cost = prompt * 0.25 / 1_000_000 + output * 1.50 / 1_000_000
    failures = [row for row in rows if not row["success"]]

    print("| Metric | Value |")
    print("| --- | --- |")
    print(f"| Intents run | {len(rows)} |")
    print(f"| Task success | {successes}/{len(rows)} ({successes / len(rows) * 100:.0f}%) |")
    print(f"| Constraint violations | {sum(len(row['violations']) for row in rows)} |")
    print(f"| Average tool calls | {statistics.mean(len(row['tool_calls']) for row in rows):.1f} |")
    print(f"| Median latency | {statistics.median(latencies):.1f}s |")
    print(f"| p95 latency | {latencies[min(len(latencies) - 1, int(len(latencies) * 0.95))]:.1f}s |")
    print(f"| Tokens (in / out) | {prompt:,} / {output:,} |")
    print(f"| Cost per intent at paid rates | ${cost / len(rows):.4f} |")
    print()
    if failures:
        print("| Intent | What went wrong |")
        print("| --- | --- |")
        for row in failures:
            reason = "; ".join(row["violations"]) or "; ".join(row["errors"]) or "unknown"
            print(f"| {row['id']}. {row['text'][:52]} | {reason[:90]} |")
    else:
        print("No failing intents in this run.")


if __name__ == "__main__":
    main()
