from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import User
from ..schemas import PlaceOrderRequest
from ..security import current_user
from ..services import cart as cart_service
from ..services import confirmations as confirmation_service
from ..services import orders as order_service

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.post("/preview")
def preview(db: Session = Depends(get_db), user: User = Depends(current_user)):
    cart = cart_service.get_open_cart(db, user)
    preview_data = confirmation_service.build_preview(db, user, cart)
    confirmation = confirmation_service.create_confirmation(db, user, cart)
    preview_data["confirmation_id"] = confirmation.id
    preview_data["expires_in_seconds"] = 600
    return preview_data


@router.post("")
def place(body: PlaceOrderRequest, db: Session = Depends(get_db), user: User = Depends(current_user)):
    order = order_service.place_order(db, user, body.confirmation_id, body.confirm_high_value)
    return order_service.order_payload(db, order)


@router.get("")
def list_orders(db: Session = Depends(get_db), user: User = Depends(current_user)):
    from ..models import Order

    orders = (
        db.query(Order).filter(Order.user_id == user.id).order_by(Order.placed_at.desc()).limit(20).all()
    )
    return {"orders": [order_service.order_payload(db, order) for order in orders]}


@router.get("/{order_id}")
def track(order_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return order_service.track_order(db, user, order_id)


@router.post("/{order_id}/cancel")
def cancel(order_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return order_service.cancel_order(db, user, order_id)
