import json

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import SessionLocal
from ..models import User
from ..security import current_user
from ..services import cart as cart_service

router = APIRouter(prefix="/api/genie", tags=["genie"])


class ChatRequest(BaseModel):
    message: str
    history: list[dict] = []


@router.post("/chat")
async def chat(body: ChatRequest, request: Request, user: User = Depends(current_user)):
    if not body.message.strip():
        raise HTTPException(400, "say something first")
    auth = request.headers.get("authorization", "")
    token = auth.split(" ", 1)[1].strip() if auth.lower().startswith("bearer ") else ""
    if not token:
        raise HTTPException(401, "missing bearer token")
    # Behind Cloud Run the request arrives as http; the app has to call itself over https.
    proto = request.headers.get("x-forwarded-proto") or request.url.scheme
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc
    base_url = f"{proto}://{host}"

    async def events():
        # Imported here so the API boots fast; the agent is only needed when someone chats.
        from ..agent.genie import run_turn

        try:
            async for event in run_turn(body.message, body.history, token, base_url):
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as exc:  # keep the stream honest instead of dying silently
            message = str(exc)
            nested = getattr(exc, "exceptions", None)
            if nested:
                message = str(nested[0])
            yield f"data: {json.dumps({'type': 'error', 'message': message[:200]})}\n\n"
        finally:
            # Short session, after the stream: a chat turn must not hold a connection.
            db = SessionLocal()
            try:
                cart = cart_service.cart_payload(db, cart_service.get_open_cart(db, user))
            finally:
                db.close()
            yield f"data: {json.dumps({'type': 'cart', 'cart': cart})}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"cache-control": "no-cache", "x-accel-buffering": "no"},
    )
