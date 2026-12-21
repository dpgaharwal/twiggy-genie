import hashlib
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Cart, Confirmation, Restaurant, User
from .eta import delivery_eta, haversine_km

DELIVERY_FEE = 29


def cart_lines(cart: Cart) -> list[dict]:
    return [
        {
            "dish_id": item.dish_id,
            "name": item.dish.name,
            "price": item.dish.price,
            "quantity": item.quantity,
        }
        for item in cart.items
    ]


def cart_total(cart: Cart) -> int:
    return sum(item.dish.price * item.quantity for item in cart.items)


def fingerprint(cart: Cart) -> str:
    parts = sorted(f"{item.dish_id}:{item.quantity}" for item in cart.items)
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def build_preview(db: Session, user: User, cart: Cart) -> dict:
    if cart is None or not cart.items:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "cart is empty")
    restaurant = db.get(Restaurant, cart.restaurant_id)
    if restaurant is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "cart has no restaurant")
    distance = haversine_km(restaurant.lat, restaurant.lng, user.lat, user.lng)
    prep = max(item.dish.prep_minutes for item in cart.items)
    subtotal = cart_total(cart)
    total = subtotal + DELIVERY_FEE
    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "items": cart_lines(cart),
        "subtotal": subtotal,
        "delivery_fee": DELIVERY_FEE,
        "total": total,
        "eta_minutes": delivery_eta(prep, distance),
        "distance_km": round(distance, 2),
        "over_budget": total > int(user.budget or 0),
        "requires_second_confirmation": total > settings.max_order_total,
    }


def create_confirmation(db: Session, user: User, cart: Cart) -> Confirmation:
    preview = build_preview(db, user, cart)
    confirmation = Confirmation(
        user_id=user.id,
        restaurant_id=preview["restaurant_id"],
        cart_fingerprint=fingerprint(cart),
        subtotal=preview["subtotal"],
        delivery_fee=preview["delivery_fee"],
        total=preview["total"],
        eta_minutes=preview["eta_minutes"],
        expires_at=datetime.now(timezone.utc)
        + timedelta(minutes=settings.confirmation_ttl_minutes),
    )
    db.add(confirmation)
    db.commit()
    db.refresh(confirmation)
    return confirmation


def consume_confirmation(db: Session, user: User, confirmation_id: str, cart: Cart) -> Confirmation:
    confirmation = db.get(Confirmation, confirmation_id)
    if confirmation is None or confirmation.user_id != user.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "unknown confirmation id")
    if confirmation.used:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "confirmation already used")
    expires_at = confirmation.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "confirmation expired, preview again")
    if cart is None or fingerprint(cart) != confirmation.cart_fingerprint:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "cart changed since preview, preview again")
    confirmation.used = True
    db.flush()
    return confirmation
