from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Dish, Restaurant, User
from ..security import current_user
from ..services.guardrails import check_dish
from ..services.search import restaurant_payload, search_restaurants

router = APIRouter(prefix="/api/restaurants", tags=["restaurants"])


@router.get("")
def list_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    veg_only: bool = False,
    jain_only: bool = False,
    min_spice: int | None = None,
    max_price: int | None = None,
    min_rating: float | None = None,
    max_eta: int | None = None,
    open_now: bool = False,
    q: str | None = None,
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return {
        "restaurants": search_restaurants(
            db,
            user=user,
            city=city or user.city,
            cuisine=cuisine,
            veg_only=veg_only,
            jain_only=jain_only,
            min_spice=min_spice,
            max_price=max_price,
            min_rating=min_rating,
            max_eta=max_eta,
            open_now=open_now,
            query=q,
            limit=limit,
        )
    }


@router.get("/{restaurant_id}")
def get_restaurant(restaurant_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "restaurant not found")
    return restaurant_payload(db, restaurant, user)


@router.get("/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    veg_only: bool = False,
    jain_only: bool = False,
    min_spice: int | None = None,
    max_price: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "restaurant not found")
    query = db.query(Dish).filter(Dish.restaurant_id == restaurant_id)
    if veg_only:
        query = query.filter(Dish.veg_type == "veg")
    if jain_only:
        query = query.filter(Dish.jain_friendly.is_(True))
    if max_price is not None:
        query = query.filter(Dish.price <= max_price)
    dishes = []
    for dish in query.order_by(Dish.price).all():
        dishes.append(
            {
                "id": dish.id,
                "name": dish.name,
                "price": dish.price,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "spice_level": dish.spice_level,
                "allergens": list(dish.allergens or []),
                "prep_minutes": dish.prep_minutes,
                "rating": dish.rating,
                "allowed": check_dish(dish, user) is None,
            }
        )
    return {"restaurant_id": restaurant.id, "restaurant_name": restaurant.name, "dishes": dishes}
