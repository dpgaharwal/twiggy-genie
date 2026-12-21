from contextlib import asynccontextmanager

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api import auth, cart, eval_token, genie, orders, restaurants
from .db import Base, engine
from .mcp.server import mcp, mcp_app
from .seed import seed_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_if_empty()
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Twiggy Commerce API",
    description="Restaurants, menus, carts and orders behind Twiggy Genie.",
    version="0.1.0",
    lifespan=lifespan,
)

class MCPPathNormalizer:
    """MCP clients post to /mcp; the mounted app wants the trailing slash."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope.get("path") == "/mcp":
            scope = dict(scope)
            scope["path"] = "/mcp/"
            scope["raw_path"] = b"/mcp/"
        await self.app(scope, receive, send)


app.add_middleware(MCPPathNormalizer)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(eval_token.router)
app.include_router(restaurants.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(genie.router)

# The MCP server lives at /mcp, on the same process and the same database.
app.mount("/mcp", mcp_app())


@app.get("/health")
@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": "twiggy-commerce"}

# The Genie UI. Built by Vite into app/static; skipped when it has not been built.
STATIC_DIR = Path(__file__).parent / "static"
if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="web")
