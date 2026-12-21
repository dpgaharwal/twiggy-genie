# Architecture

One container, one Postgres, one public URL. The API, the MCP server and the Genie UI are the same
process, and the agent reaches the tools through the same endpoint a stranger's MCP client uses.

```
                    ┌──────────────────────── Cloud Run (asia-south1) ────────────────────────┐
                    │                                                                        │
  browser ──────────┼──► /                static React build (Genie UI)                     │
                    │                                                                        │
  browser ──────────┼──► /api/genie/chat  Genie agent ──► MCP client ──► /mcp ──┐              │
                    │        │                                                   │              │
  MCP client ───────┼──► /mcp ─────────────────────────────────────────────────► service layer   │
  (Claude Desktop)  │        │                                                   │              │
                    │        └── Gemini 3.1 Flash Lite (tool calling)            ▼              │
                    │                                                     guardrails + SQLAlchemy │
                    └────────────────────────────────────────────────────────────┼───────────────┘
                                                                                 ▼
                                                                       Neon Postgres (Singapore)
```

## Why the agent goes through MCP

Genie could import the service functions and skip the network hop. It does not: it opens a real MCP
client session against its own `/mcp` with the user's token. That makes "the same tools" a fact
rather than a claim, and it means a bug in the MCP auth or schema shows up when the agent runs, not
only when an external client hits it.

The cost is one local HTTP round trip per tool call and one extra session per chat turn. On a warm
instance that is tens of milliseconds, which is small next to the model call.

## Data model

| Table | Holds | Notes |
| --- | --- | --- |
| `users` | profile, diet, allergens, budget, lat/lng | password is a bcrypt hash, never returned |
| `restaurants` | 120 rows, dataset ids untouched | `is_open` decides whether it can take orders |
| `dishes` | 3000 rows, dataset ids untouched | `allergens` is a JSON list, `jain_friendly` a flag |
| `carts` | one open cart per user | `restaurant_id` enforces a single restaurant per order |
| `cart_items` | dish + quantity | unique per dish inside a cart in practice |
| `orders`, `order_items` | the placed order, price captured at placement | totals frozen so a menu edit cannot change history |
| `order_events` | status transitions | the lifecycle simulator appends here |
| `confirmations` | id, user, cart hash, totals, expiry, used | the only key that unlocks `place_order` |

## Confirmation flow

```
agent            preview_order                 db                  place_order
  │                    │                        │                       │
  ├─ call ────────────►│  hash(cart) ──────────►│ insert confirmation   │
  │◄── id, totals ─────┤                        │ (10 min, used=false)  │
  │                    │                        │                       │
  │  asks the user, waits for a yes             │                       │
  │                    │                        │                       │
  ├─ call with id ──────────────────────────────────────────────────────►│
  │                    │                        │  check user, expiry,  │
  │                    │                        │  hash, used ─────────►│
  │                    │                        │  mark used + insert   │
  │◄──────────────────────────────────────────────────── order ──────────┤
```

The hash covers `dish_id:quantity` pairs, so changing the cart after a preview invalidates the id.
A second `place_order` with the same id fails on `used`.

## Guardrail placement

Everything that must not depend on the model runs before the model can influence it:

- `add_to_cart` re-reads the dish, checks diet and allergens against the user row, and refuses.
- `place_order` re-checks every item (the profile may have changed between preview and placement),
  checks the confirmation id, and enforces the Rs 2000 second-confirmation rule.
- Restaurant descriptions are cleaned at the service boundary and never sent to the model; tool
  payloads carry ids, names, prices and flags only.
- The system prompt repeats the rules for tone and judgement, but the prompt is not the enforcement.

## Order status without a queue

There is no worker. `orders` stores `placed_at` and `eta_minutes`; `track_order` computes the stage
from elapsed minutes (ACCEPTED at 2, PREPARING at 5, OUT_FOR_DELIVERY at 12, DELIVERED at the ETA)
and appends a row to `order_events` when the stage moves. Restarting the service changes nothing,
because the state is derived rather than scheduled.

## Trade-offs

- **Python, not Spring Boot.** Java is the author's day job and the MCP Java SDK is slower to stand
  up. The dataset, the agent loop and the eval script all move faster in Python; the patterns are the
  same ones used in his Spring/FastAPI work.
- **No queue, no Redis.** The status simulator removes a moving part that could fail during the
  evaluation window.
- **Stateless MCP.** No session state means the hidden tests can hit any instance, in any order.
- **Scale to zero.** A warm instance would remove the cold start, but it costs money every month and
  the API endpoints are cheap to wake.
- **No preference memory (G2) yet.** It needs order history to be interesting, and there is one
  evening of it.
- **The UI is hand-styled Tailwind with a small set of tokens** rather than a component library:
  fewer moving parts, and the design decisions stay visible in the source.
