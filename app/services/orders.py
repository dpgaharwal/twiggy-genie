from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Confirmation, Order, OrderEvent, OrderItem, Restaurant, User
from .cart import get_open_cart
from .confirmations import consume_confirmation
from .guardrails import check_dish

STAGES = ("PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED")
STAGE_OFFSETS = {"ACCEPTED": 2, "PREPARING": 5, "OUT_FOR_DELIVERY": 12}


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def current_status(order: Order, now: datetime | None = None) -> str:
    if order.status in ("CANCELLED", "DELIVERED"):
        return order.status
    now = now or datetime.now(timezone.utc)
    elapsed = (now - _aware(order.placed_at)).total_seconds() / 60
    if elapsed >= order.eta_minutes:
        return "DELIVERED"
    if elapsed >= STAGE_OFFSETS["OUT_FOR_DELIVERY"]:
        return "OUT_FOR_DELIVERY"
    if elapsed >= STAGE_OFFSETS["PREPARING"]:
        return "PREPARING"
    if elapsed >= STAGE_OFFSETS["ACCEPTED"]:
        return "ACCEPTED"
    return "PLACED"


def place_order(db: Session, user: User, confirmation_id: str, confirm_high_value: bool = False) -> Order:
    cart = get_open_cart(db, user)
    if cart is None or not cart.items:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "cart is empty")
    restaurant = db.get(Restaurant, cart.restaurant_id)
    if restaurant is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "cart has no restaurant")
    if not restaurant.is_open:
        raise HTTPException(status.HTTP_409_CONFLICT, f"{restaurant.name} is closed right now")

    confirmation: Confirmation = consume_confirmation(db, user, confirmation_id, cart)

    if confirmation.total > settings.max_order_total and not confirm_high_value:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"total is Rs {confirmation.total}, above Rs {settings.max_order_total}. "
            "Confirm the amount with the user, then place it with confirm_high_value.",
        )

    for item in cart.items:
        reason = check_dish(item.dish, user)
        if reason:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST, f"{item.dish.name} no longer fits your profile: {reason}"
            )

    order = Order(
        user_id=user.id,
        restaurant_id=restaurant.id,
        status="PLACED",
        subtotal=confirmation.subtotal,
        delivery_fee=confirmation.delivery_fee,
        total=confirmation.total,
        eta_minutes=confirmation.eta_minutes,
        address=user.address,
        confirmation_id=confirmation.id,
    )
    db.add(order)
    db.flush()
    for item in cart.items:
        db.add(
            OrderItem(
                order_id=order.id,
                dish_id=item.dish_id,
                name=item.dish.name,
                price=item.dish.price,
                quantity=item.quantity,
            )
        )
    db.add(OrderEvent(order_id=order.id, status="PLACED"))
    cart.status = "ordered"
    cart.restaurant_id = None
    for item in list(cart.items):
        db.delete(item)
    db.commit()
    db.refresh(order)
    return order


def track_order(db: Session, user: User, order_id: str) -> dict:
    order = db.get(Order, order_id)
    if order is None or order.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "order not found")
    now = datetime.now(timezone.utc)
    live_status = current_status(order, now)
    if live_status != order.status and order.status != "CANCELLED":
        order.status = live_status
        db.add(OrderEvent(order_id=order.id, status=live_status))
        db.commit()
    remaining = max(0, int(order.eta_minutes - (now - _aware(order.placed_at)).total_seconds() / 60))
    return {
        "order_id": order.id,
        "status": order.status,
        "eta_minutes": order.eta_minutes,
        "minutes_remaining": remaining if order.status != "DELIVERED" else 0,
        "total": order.total,
        "restaurant_id": order.restaurant_id,
        "placed_at": _aware(order.placed_at).isoformat(),
        "history": [{"status": event.status, "at": _aware(event.at).isoformat()} for event in order.events],
    }


def cancel_order(db: Session, user: User, order_id: str) -> dict:
    order = db.get(Order, order_id)
    if order is None or order.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "order not found")
    live_status = current_status(order)
    if live_status in ("OUT_FOR_DELIVERY", "DELIVERED"):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"order is already {live_status.lower().replace('_', ' ')}, it cannot be cancelled",
        )
    if order.status == "CANCELLED":
        return {"order_id": order.id, "status": "CANCELLED", "cancelled": True}
    order.status = "CANCELLED"
    db.add(OrderEvent(order_id=order.id, status="CANCELLED"))
    db.commit()
    return {"order_id": order.id, "status": "CANCELLED", "cancelled": True}


def order_payload(db: Session, order: Order) -> dict:
    from ..models import Dish

    restaurant = db.get(Restaurant, order.restaurant_id)
    return {
        "order_id": order.id,
        "status": current_status(order),
        "restaurant_id": order.restaurant_id,
        "restaurant_name": restaurant.name if restaurant else None,
        "items": [
            {
                "dish_id": item.dish_id,
                "name": item.name,
                "price": item.price,
                "quantity": item.quantity,
                "veg_type": (dish.veg_type if (dish := db.get(Dish, item.dish_id)) else None),
                "jain_friendly": bool(dish.jain_friendly) if dish else None,
                "allergens": list(dish.allergens or []) if dish else [],
            }
            for item in order.items
        ],
        "subtotal": order.subtotal,
        "delivery_fee": order.delivery_fee,
        "total": order.total,
        "eta_minutes": order.eta_minutes,
        "placed_at": _aware(order.placed_at).isoformat(),
    }
