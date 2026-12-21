from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import User
from ..schemas import AddItemRequest, UpdateItemRequest
from ..security import current_user
from ..services import cart as cart_service

router = APIRouter(prefix="/api/cart", tags=["cart"])


@router.get("")
def view_cart(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return cart_service.cart_payload(db, cart_service.get_open_cart(db, user))


@router.post("/items")
def add_item(body: AddItemRequest, db: Session = Depends(get_db), user: User = Depends(current_user)):
    cart = cart_service.add_item(db, user, body.dish_id, body.quantity)
    return cart_service.cart_payload(db, cart)


@router.patch("/items/{item_id}")
def update_item(
    item_id: str, body: UpdateItemRequest, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    cart = cart_service.update_item(db, user, item_id, body.quantity)
    return cart_service.cart_payload(db, cart)


@router.delete("/items/{item_id}")
def remove_item(item_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    cart = cart_service.remove_item(db, user, item_id)
    return cart_service.cart_payload(db, cart)


@router.delete("")
def clear(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return cart_service.cart_payload(db, cart_service.clear_cart(db, user))
