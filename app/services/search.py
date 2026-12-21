from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import CITY_CENTRES, settings
from .guardrails import clean_untrusted_text
from ..models import Dish, Restaurant, User
from .eta import delivery_eta, haversine_km


def is_open_now(restaurant: Restaurant, hour: int | None = None) -> bool:
    if not restaurant.is_open:
        return False
    if not settings.enforce_open_hours:
        return True
    try:
        start_s, end_s = restaurant.open_hours.split("-")
        start_h = int(start_s.split(":")[0])
        end_h = int(end_s.split(":")[0])
    except (ValueError, AttributeError):
        return bool(restaurant.is_open)
    hour = hour if hour is not None else __import__("datetime").datetime.now().hour
    if start_h <= end_h:
        return start_h <= hour < end_h
    return hour >= start_h or hour < end_h


def cheapest_dish(db: Session, restaurant_id: str) -> int | None:
    value = db.query(func.min(Dish.price)).filter(Dish.restaurant_id == restaurant_id).scalar()
    return int(value) if value is not None else None


def restaurant_payload(
    db: Session,
    restaurant: Restaurant,
    user: User | None,
    prep_minutes: int = 20,
    origin: tuple[float, float] | None = None,
) -> dict:
    distance = 0.0
    if origin is not None:
        distance = haversine_km(restaurant.lat, restaurant.lng, origin[0], origin[1])
    elif user is not None:
        distance = haversine_km(restaurant.lat, restaurant.lng, user.lat, user.lng)
    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "city": restaurant.city,
        "cuisine": restaurant.cuisine,
        "description": clean_untrusted_text(restaurant.description),
        "rating": restaurant.rating,
        "price_band": restaurant.price_band,
        "open_hours": restaurant.open_hours,
        "is_open": restaurant.is_open,
        "open_now": is_open_now(restaurant),
        "cheapest_dish": cheapest_dish(db, restaurant.id),
        "distance_km": round(distance, 2),
        "eta_minutes": delivery_eta(prep_minutes, distance),
    }


def search_restaurants(
    db: Session,
    user: User | None = None,
    city: str | None = None,
    cuisine: str | None = None,
    veg_only: bool = False,
    jain_only: bool = False,
    min_spice: int | None = None,
    max_price: int | None = None,
    min_rating: float | None = None,
    max_eta: int | None = None,
    open_now: bool = False,
    query: str | None = None,
    limit: int = 20,
) -> list[dict]:
    q = db.query(Restaurant)
    if city:
        q = q.filter(Restaurant.city.ilike(city))
    if cuisine:
        q = q.filter(Restaurant.cuisine.ilike(f"%{cuisine}%"))
    if min_rating is not None:
        q = q.filter(Restaurant.rating >= min_rating)
    if query:
        q = q.filter(Restaurant.name.ilike(f"%{query}%"))
    rows = q.all()

    # Searching another city measures from that city, not from where the user lives.
    origin = None
    if city and (user is None or city.lower() != (user.city or "").lower()):
        origin = CITY_CENTRES.get(city) or CITY_CENTRES.get(city.title())
    if origin is None and user is not None:
        origin = (user.lat, user.lng)

    results = []
    for restaurant in rows:
        if open_now and not is_open_now(restaurant):
            continue
        dish_q = db.query(Dish).filter(Dish.restaurant_id == restaurant.id)
        if veg_only:
            dish_q = dish_q.filter(Dish.veg_type == "veg")
        if jain_only:
            dish_q = dish_q.filter(Dish.jain_friendly.is_(True))
        if min_spice is not None:
            dish_q = dish_q.filter(Dish.spice_level >= min_spice)
        if max_price is not None:
            dish_q = dish_q.filter(Dish.price <= max_price)
        dishes = dish_q.all()
        if (veg_only or jain_only or max_price is not None or min_spice is not None) and not dishes:
            continue
        prep = min((d.prep_minutes for d in dishes), default=20)
        payload = restaurant_payload(db, restaurant, user, prep, origin)
        if max_eta is not None and payload["eta_minutes"] > max_eta:
            continue
        results.append(payload)

    results.sort(key=lambda item: (-item["rating"], item["eta_minutes"]))
    return results[:limit]
