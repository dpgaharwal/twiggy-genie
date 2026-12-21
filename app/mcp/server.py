"""Remote MCP server: the ordering tools Twiggy exposes to any AI assistant."""

from contextvars import ContextVar

from fastapi import HTTPException
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.responses import JSONResponse

from ..db import SessionLocal
from ..models import User
from ..security import user_from_token

# The bearer token on each request resolves to a user here, and the tools read it back.
current_user_id: ContextVar[str | None] = ContextVar("current_user_id", default=None)

mcp = FastMCP(
    "twiggy-genie",
    instructions=(
        "Twiggy food ordering. Search restaurants, read menus, build a cart, preview an order to "
        "get a confirmation id, then place it. Always preview before placing and never invent ids."
    ),
    stateless_http=True,
    json_response=True,
    streamable_http_path="/",
    # Hosted behind Cloud Run, so the SDK's localhost-only host check has to go.
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)


class MCPAuthMiddleware:
    """Rejects requests without a valid bearer token and pins the user for the tools."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {key.lower(): value for key, value in scope.get("headers", [])}
        raw = headers.get(b"authorization", b"").decode("latin-1")
        if not raw.lower().startswith("bearer "):
            await JSONResponse({"error": "missing bearer token"}, status_code=401)(scope, receive, send)
            return

        token = raw.split(" ", 1)[1].strip()
        db = SessionLocal()
        try:
            user = user_from_token(token, db)
            user_id = user.id
        except HTTPException as exc:
            await JSONResponse({"error": exc.detail}, status_code=exc.status_code)(scope, receive, send)
            return
        finally:
            db.close()

        current_user_id.set(user_id)
        await self.app(scope, receive, send)


def current_user(db) -> User:
    user_id = current_user_id.get()
    if not user_id:
        raise HTTPException(401, "no user on this request")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(401, "unknown user")
    return user


from . import tools  # noqa: E402  (registers the tools on import)

tools.register(mcp)


def mcp_app():
    return MCPAuthMiddleware(mcp.streamable_http_app())
