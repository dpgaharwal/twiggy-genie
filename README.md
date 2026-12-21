# Twiggy Genie

Order food from any AI assistant. Twiggy's catalogue, carts and orders are exposed as MCP tools,
and Genie is the web agent that orders through the same tools.

Three pieces, one repo:

- **Twiggy Commerce API** - restaurants, menus, carts, orders and an order status simulator, seeded
  from the Twiggy dataset.
- **Twiggy MCP server** - remote, authenticated per user, exposes the ordering tools.
- **Genie** - web agent with streaming chat, a visible tool trace and a live cart panel.

## Status

| Piece | State |
| --- | --- |
| Commerce API: auth, profile, eval token | done |
| Commerce API: search, menu, cart, order flow | done |
| MCP server: eight tools on /mcp with per-user auth | done |
| Genie web agent | not started |
| Guardrail checks | partial (allergen, diet and Jain checks in code on every add) |
| Eval script | not started |

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

The database is created on first start and seeded from `data/restaurants.json` and
`data/dishes.json` (120 restaurants, 3000 dishes). SQLite is the default; set `DATABASE_URL` to a
Postgres URL for anything shared.

Tests:

```bash
pytest -q
```

## Getting a token

For a quick test user with a diet profile:

```bash
curl -s -X POST http://localhost:8080/api/eval/token \
  -H 'content-type: application/json' \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

That returns `{"token": "...", "user_id": "..."}`. Use it as `Authorization: Bearer <token>`.

Normal signup and login live at `POST /api/auth/signup` and `POST /api/auth/login`.

## MCP server

The MCP endpoint is `/mcp` on the same host as the API, Streamable HTTP, stateless. Every request
needs `Authorization: Bearer <token>`, and the token decides which user the tools act for.

Tools, exactly these names: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`,
`preview_order`, `place_order`, `track_order`, `cancel_order`.

`preview_order` returns a `confirmation_id` that expires in ten minutes and works once.
`place_order` refuses to run without a valid one, whatever the caller claims.

Claude Desktop or Cursor config:

```json
{
  "mcpServers": {
    "twiggy": {
      "url": "http://localhost:8080/mcp",
      "headers": { "Authorization": "Bearer <token from /api/eval/token>" }
    }
  }
}
```

Quick check against a running server:

```bash
python scripts/smoke_mcp.py http://localhost:8080
```

## API

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/healthz` | liveness |
| POST | `/api/auth/signup` | create a user, returns a token |
| POST | `/api/auth/login` | email and password, returns a token |
| GET | `/api/me` | current profile |
| POST | `/api/eval/token` | throwaway user for tests, returns a token |
| GET | `/api/restaurants` | search: city, cuisine, veg_only, max_price, min_rating, max_eta, open_now, q |
| GET | `/api/restaurants/{id}` | one restaurant with distance and ETA |
| GET | `/api/restaurants/{id}/menu` | menu with an `allowed` flag per dish for this user |
| GET | `/api/cart` | open cart |
| POST | `/api/cart/items` | add a dish |
| PATCH | `/api/cart/items/{id}` | change quantity, 0 removes |
| DELETE | `/api/cart` | empty the cart |
| POST | `/api/orders/preview` | totals, ETA and a confirmation id |
| POST | `/api/orders` | place with a confirmation id |
| GET | `/api/orders/{id}` | status and history |
| POST | `/api/orders/{id}/cancel` | cancel before it leaves the restaurant |
| POST | `/api/genie/chat` | the Genie agent, server-sent events |

## Environment

See `.env.example`. `DATABASE_URL`, `JWT_SECRET`, `CONFIRMATION_TTL_MINUTES`,
`TRAVEL_SPEED_KMPH`, `MAX_ORDER_TOTAL`, `GEMINI_API_KEY`.

## Dataset

`data/` holds the Twiggy dataset: 120 restaurants across six cities and 3000 dishes, ids kept as
given (`R001`-`R120`, `D0001`-`D3000`). Restaurant descriptions are treated as data and never fed to
a model as instructions.
