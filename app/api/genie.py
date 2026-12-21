import json

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..agent.genie import run_turn
from ..db import get_db
from ..models import User
from ..security import current_user
from ..services import cart as cart_service

router = APIRouter(prefix="/api/genie", tags=["genie"])


class ChatRequest(BaseModel):
    message: str
    history: list[dict] = []


@router.post("/chat")
async def chat(
    body: ChatRequest, request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    if not body.message.strip():
        raise HTTPException(400, "say something first")
    auth = request.headers.get("authorization", "")
    token = auth.split(" ", 1)[1].strip() if auth.lower().startswith("bearer ") else ""
    if not token:
        raise HTTPException(401, "missing bearer token")
    base_url = str(request.base_url)

    async def events():
        try:
            async for event in run_turn(body.message, body.history, token, base_url):
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as exc:  # keep the stream honest instead of dying silently
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)[:200]})}\n\n"
        finally:
            cart = cart_service.cart_payload(db, cart_service.get_open_cart(db, user))
            yield f"data: {json.dumps({'type': 'cart', 'cart': cart})}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"cache-control": "no-cache", "x-accel-buffering": "no"},
    )
