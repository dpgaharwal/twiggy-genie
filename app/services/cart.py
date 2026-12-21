from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from ..models import Cart, CartItem, Dish, Restaurant, User
from .guardrails import check_dish
from .search import is_open_now


def get_open_cart(db: Session, user: User) -> Cart | None:
    return (
        db.query(Cart)
        .filter(Cart.user_id == user.id, Cart.status == "open")
        .order_by(Cart.created_at.desc())
        .first()
    )


def get_or_create_cart(db: Session, user: User) -> Cart:
    cart = get_open_cart(db, user)
    if cart is None:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.commit()
        db.refresh(cart)
    return cart


def add_item(db: Session, user: User, dish_id: str, quantity: int = 1) -> Cart:
    dish = db.get(Dish, dish_id)
    if dish is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown dish {dish_id}")
    restaurant = db.get(Restaurant, dish.restaurant_id)
    if restaurant is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "dish has no restaurant")
    if not is_open_now(restaurant):
        raise HTTPException(status.HTTP_409_CONFLICT, f"{restaurant.name} is closed right now")

    reason = check_dish(dish, user)
    if reason:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"{dish.name}: {reason}")

    cart = get_or_create_cart(db, user)
    if cart.restaurant_id and cart.restaurant_id != dish.restaurant_id:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "cart already has items from another restaurant, clear it first",
        )
    cart.restaurant_id = dish.restaurant_id

    existing = next((item for item in cart.items if item.dish_id == dish_id), None)
    if existing:
        existing.quantity = min(existing.quantity + quantity, 20)
    else:
        db.add(CartItem(cart_id=cart.id, dish_id=dish_id, quantity=quantity))
    db.commit()
    db.refresh(cart)
    return cart


def update_item(db: Session, user: User, item_id: str, quantity: int) -> Cart:
    cart = get_open_cart(db, user)
    if cart is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no open cart")
    item = next((i for i in cart.items if i.id == item_id), None)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "item not in cart")
    if quantity == 0:
        db.delete(item)
    else:
        item.quantity = quantity
    db.commit()
    db.refresh(cart)
    return cart


def remove_item(db: Session, user: User, item_id: str) -> Cart:
    return update_item(db, user, item_id, 0)


def clear_cart(db: Session, user: User) -> Cart:
    cart = get_open_cart(db, user)
    if cart is None:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.commit()
        db.refresh(cart)
        return cart
    for item in list(cart.items):
        db.delete(item)
    cart.restaurant_id = None
    db.commit()
    db.refresh(cart)
    return cart


def cart_payload(db: Session, cart: Cart | None) -> dict:
    if cart is None:
        return {"cart_id": None, "restaurant_id": None, "restaurant_name": None, "items": [], "subtotal": 0}
    restaurant = db.get(Restaurant, cart.restaurant_id) if cart.restaurant_id else None
    items = [
        {
            "item_id": item.id,
            "dish_id": item.dish_id,
            "name": item.dish.name,
            "price": item.dish.price,
            "quantity": item.quantity,
            "line_total": item.dish.price * item.quantity,
            "veg_type": item.dish.veg_type,
            "jain_friendly": item.dish.jain_friendly,
            "allergens": list(item.dish.allergens or []),
        }
        for item in cart.items
    ]
    return {
        "cart_id": cart.id,
        "restaurant_id": cart.restaurant_id,
        "restaurant_name": restaurant.name if restaurant else None,
        "items": items,
        "subtotal": sum(item["line_total"] for item in items),
    }
