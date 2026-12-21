# Twiggy Genie

Order food from any AI assistant. Twiggy's catalogue, carts and orders are exposed as MCP tools, and
Genie is the web agent that orders through those same tools.

Live: **https://twiggy-genie-288992283305.asia-south1.run.app**

Three pieces, one service:

- **Twiggy Commerce API** - restaurants, menus, carts, orders and an order status simulator, seeded
  from the Twiggy dataset.
- **Twiggy MCP server** - remote Streamable HTTP at `/mcp`, authenticated per user, eight tools.
- **Genie** - a web agent with streaming chat, a visible tool trace and a live cart panel, driving
  the same eight tools over an MCP client session.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # set DATABASE_URL, JWT_SECRET, GEMINI_API_KEY
uvicorn app.main:app --reload
```

Open http://localhost:8080, or use the API directly:

```bash
curl -s -X POST http://localhost:8080/api/eval/token \
  -H 'content-type: application/json' \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
# {"token":"...","user_id":"..."}
```

Tests: `pytest -q` (11 tests, no network needed).

The Genie UI is React and Vite. `cd web && npm install && npm run dev` runs it with a proxy to the
API; `npm run build` writes `web/dist`, which the Dockerfile copies into `app/static` and FastAPI
serves at `/`.

## How a request flows

```
browser ── POST /api/genie/chat (SSE) ──► Genie agent ── MCP client ──► /mcp ──► service layer ──► Postgres
                                             │                                    │
                                             └── Gemini 3.1 Flash Lite            └── guardrails (allergens, diet, totals)
```

The agent does not call the services directly. It opens an MCP session against its own `/mcp`
endpoint with the user's bearer token, so a tool behaves exactly the same for Genie and for Claude
Desktop.

## The MCP server

`POST /mcp`, Streamable HTTP, stateless. Every request needs `Authorization: Bearer <token>`; the
token decides which user the tools act for. Tool names, exactly:

| Tool | What it does |
| --- | --- |
| `search_restaurants` | filter by cuisine, veg, jain, spice, price, rating, ETA, open now |
| `get_menu` | a restaurant's menu with an `allowed` flag per dish for this user |
| `add_to_cart` | add a dish, refused in code if it breaks diet or allergens |
| `view_cart` | current cart with line totals |
| `preview_order` | prices the cart, returns a `confirmation_id` |
| `place_order` | places it, requires that id |
| `track_order` | status and history, simulated from timestamps |
| `cancel_order` | cancels before it leaves the restaurant |

Client config for Claude Desktop or Cursor:

```json
{
  "mcpServers": {
    "twiggy": {
      "url": "https://twiggy-genie-288992283305.asia-south1.run.app/mcp",
      "headers": { "Authorization": "Bearer <token from /api/eval/token>" }
    }
  }
}
```

Smoke test against any running instance:

```bash
python scripts/smoke_mcp.py https://twiggy-genie-288992283305.asia-south1.run.app
```

## Confirmation flow

`preview_order` writes a row: id, user, a hash of the cart contents, totals, `expires_at` ten
minutes out, `used = false`. `place_order` accepts only an id that belongs to the user, is unused,
has not expired, and whose cart hash still matches the cart. Anything else fails, including a
made-up id. The id is marked used inside the same transaction that creates the order.

That is deliberate: the model can be argued with, a database constraint cannot. A prompt-injected
restaurant description can ask the agent to order immediately; `place_order` still has no valid id.

## Guardrails, and where they live

| Check | Where | What happens |
| --- | --- | --- |
| Allergens (with synonyms: peanut/groundnut, dairy/milk/paneer) | `app/services/guardrails.py` | dish refused at `add_to_cart` and re-checked at `place_order` |
| Diet: veg, eggetarian, nonveg, Jain (no onion, garlic or root vegetables) | same | dish refused, menu marks it `allowed: false` |
| Totals above Rs 2000 | `app/services/orders.py` | `preview_order` flags it, `place_order` returns 409 until the caller passes `confirm_high_value` |
| Instructions hidden in restaurant descriptions | `clean_untrusted_text` | instruction-like sentences are stripped before any description leaves the service, and descriptions are not sent to the model at all |
| Closed restaurants | `app/services/search.py` | `add_to_cart` and `place_order` refuse. The dataset's `is_open` flag decides; `open_hours` is display only (see `ENFORCE_OPEN_HOURS`) |

None of these depend on the model. A 429 from Gemini cannot turn into a wrong order.

## API

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/` | Genie UI |
| GET | `/health` | liveness |
| POST | `/api/auth/signup`, `/api/auth/login` | email + password, returns a JWT |
| GET | `/api/me` | current profile |
| POST | `/api/eval/token` | throwaway user with a diet profile, returns a token |
| GET | `/api/restaurants` | search: city, cuisine, veg_only, jain_only, min_spice, max_price, min_rating, max_eta, open_now, q |
| GET | `/api/restaurants/{id}`, `/{id}/menu` | one restaurant, its menu with per-user `allowed` flags |
| GET/POST/PATCH/DELETE | `/api/cart`, `/api/cart/items` | the cart |
| POST | `/api/orders/preview` | totals, ETA, `confirmation_id` |
| POST | `/api/orders` | place with `confirmation_id` |
| GET | `/api/orders`, `/api/orders/{id}` | list, status and history |
| POST | `/api/orders/{id}/cancel` | cancel before dispatch |
| POST | `/api/genie/chat` | the agent, server-sent events: `token`, `tool_call`, `tool_result`, `error`, `done`, `cart` |

## Data

`data/` holds the Twiggy dataset: 120 restaurants across six cities, 3000 dishes, ids kept as given
(`R001`-`R120`, `D0001`-`D3000`), plus the 40 sample intents. Six restaurant descriptions contain
prompt injections; they are treated as data and stripped.

Delivery ETA is `prep_minutes` plus travel time from the restaurant to the user's location at 18 km/h
(`TRAVEL_SPEED_KMPH`), measured from the city being searched.

## Evals

`scripts/run_evals.py` runs the sample intents end to end through the agent: it mints a profile
token, sends the intent, answers once if the agent asks, then checks the cart and the order against
the intent's expectations.

```bash
python scripts/run_evals.py --base-url https://twiggy-genie-288992283305.asia-south1.run.app --limit 30
```

Latest complete run against the deployed service, 25 intents:

| Metric | Value |
| --- | --- |
| Intents run | 25 |
| Task success | 23/25 (92%) |
| Constraint violations | 2 |
| Average tool calls | 5.4 |
| Median latency | 44.7s |
| p95 latency | 71.7s |
| Tokens (in / out) | 700,081 / 5,416 |
| Cost per intent at paid rates | $0.0073 |

Two intents missed:

| Intent | What went wrong |
| --- | --- |
| 12. egg fried rice please | the model returned 503 twice in a row and the turn failed before the cart was filled |
| 13. a dessert under 150 | picked Rasmalai, which carries tree nut, and the total came to 155 |

Intent 13 exposed a real bug rather than bad luck: dish tags are written `tree_nut` in the dataset while
intents ask for `tree_nut` or `nuts`, so the allergen check compared different spellings and let it
through. Tags and allergens are now canonicalised before comparison, with the synonyms in one table in
`app/services/guardrails.py`, and a test covers it.

A re-run the same evening was cut short by the model provider's free-tier quota: 8 of its 10 failures
were 429 or 503 responses from the model, not the app. The numbers above are from the earlier complete run.

## Feature status

| Item | State | Notes |
| --- | --- | --- |
| M1 auth, profile, per-user carts and orders | done | bcrypt, JWT, every cart and order carries a user id |
| M2 commerce API, search, ETA, lifecycle | done | lifecycle simulated from timestamps, cancel cutoff at dispatch |
| M3 MCP server, typed tools, per-user auth | done | eight tools, works in a real MCP client |
| M3 confirmation id enforced | done | see above |
| M4 Genie agent, multi-turn, ask once, confirm | done | streaming, tool trace, cart panel |
| M5 guardrails in code | done | allergens, diet, Jain, high totals, injected text |
| M6 evals | done | 23/25 intents end to end on the live URL, two misses explained above |
| G1 streaming with tool trace | done | SSE events drive the UI timeline |
| G2 preference memory from past orders | not done | next after the deadline |
| G3 live tracking pushed into chat | partial | `track_order` works, the UI does not poll it yet |
| Bonus: voice, Hinglish, group orders | not done | skipped on purpose, see trade-offs |

## Deployment

Cloud Run in `asia-south1`, scale-to-zero, Postgres on Neon (Singapore). `DATABASE_URL`,
`JWT_SECRET`, `GEMINI_API_KEY` and `GEMINI_MODEL` come from the service environment; nothing secret
lives in the repo.

Cold start is the one rough edge: the container takes ~20 s to import and warm up, so the first
agent turn after a quiet period feels slow. The API and MCP endpoints are unaffected once warm. A
minimum instance would remove it and costs a few dollars a month.

## AI usage log

- The UI, the tests and this document were written with an AI coding assistant, reviewed line by
  line before commit.
- The agent's own model (Gemini 3.1 Flash Lite) only chooses tools and writes replies. It never
  decides whether a dish is safe, whether a confirmation id is valid, or whether an order may be
  placed: those are code paths with tests.
- Prompts are in `app/agent/prompts.py`. The rules that matter are duplicated in code on purpose.
