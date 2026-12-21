"""The eight ordering tools. Each one goes through the same service layer as the HTTP API."""

from fastapi import HTTPException
from mcp.server.fastmcp.exceptions import ToolError
from sqlalchemy.orm import Session

from ..db import SessionLocal
from ..services import cart as cart_service
from ..services import confirmations as confirmation_service
from ..services import orders as order_service
from ..services.guardrails import check_dish
from ..services.search import search_restaurants as search_service


def _session() -> Session:
    return SessionLocal()


def _fail(exc: HTTPException) -> ToolError:
    detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
    return ToolError(detail)


def register(mcp) -> None:
    from .server import current_user

    @mcp.tool(name="search_restaurants")
    def search_restaurants(
        cuisine: str | None = None,
        veg_only: bool = False,
        jain_only: bool = False,
        min_spice: int | None = None,
        max_price: int | None = None,
        min_rating: float | None = None,
        max_eta: int | None = None,
        open_now: bool = True,
        limit: int = 10,
    ) -> dict:
        """Search restaurants in the user's city.

        Args:
            cuisine: filter by cuisine, for example "South Indian" or "Biryani".
            veg_only: only restaurants that serve vegetarian dishes.
            jain_only: only restaurants with Jain-friendly dishes (no onion, garlic or root vegetables).
            min_spice: only restaurants with a dish at or above this spice level, 1 to 5.
            max_price: highest dish price in rupees.
            min_rating: minimum restaurant rating.
            max_eta: maximum delivery time in minutes.
            open_now: only restaurants that are open right now.
            limit: how many restaurants to return.
        """
        db = _session()
        try:
            user = current_user(db)
            rows = search_service(
                db,
                user=user,
                city=user.city,
                cuisine=cuisine,
                veg_only=veg_only,
                jain_only=jain_only,
                min_spice=min_spice,
                max_price=max_price,
                min_rating=min_rating,
                max_eta=max_eta,
                open_now=open_now,
                limit=max(1, min(limit, 25)),
            )
            # Only what the model needs: no descriptions, no coordinates.
            slim = [
                {
                    "id": row["id"],
                    "name": row["name"],
                    "cuisine": row["cuisine"],
                    "rating": row["rating"],
                    "price_band": row["price_band"],
                    "cheapest_dish": row["cheapest_dish"],
                    "eta_minutes": row["eta_minutes"],
                    "open_now": row["open_now"],
                }
                for row in rows
            ]
            return {"city": user.city, "count": len(slim), "restaurants": slim}
        finally:
            db.close()

    @mcp.tool(name="get_menu")
    def get_menu(
        restaurant_id: str, veg_only: bool = False, jain_only: bool = False, max_price: int | None = None
    ) -> dict:
        """Read the menu of one restaurant.

        Args:
            restaurant_id: dataset id such as "R001".
            veg_only: only vegetarian dishes.
            jain_only: only Jain-friendly dishes.
            max_price: highest price in rupees.
        """
        from ..models import Dish, Restaurant

        db = _session()
        try:
            user = current_user(db)
            restaurant = db.get(Restaurant, restaurant_id)
            if restaurant is None:
                raise ToolError(f"unknown restaurant {restaurant_id}")
            query = db.query(Dish).filter(Dish.restaurant_id == restaurant_id)
            if veg_only:
                query = query.filter(Dish.veg_type == "veg")
            if jain_only:
                query = query.filter(Dish.jain_friendly.is_(True))
            if max_price is not None:
                query = query.filter(Dish.price <= max_price)
            dishes = []
            for dish in query.order_by(Dish.price).limit(15).all():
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
                        "allowed": check_dish(dish, user) is None,
                    }
                )
            return {
                "restaurant_id": restaurant.id,
                "restaurant_name": restaurant.name,
                "open_now": restaurant.is_open,
                "dishes": dishes,
            }
        finally:
            db.close()

    @mcp.tool(name="add_to_cart")
    def add_to_cart(dish_id: str, quantity: int = 1) -> dict:
        """Add a dish to the cart. Refuses dishes that break the user's diet or allergens.

        Args:
            dish_id: dataset id such as "D0001".
            quantity: how many to add.
        """
        db = _session()
        try:
            user = current_user(db)
            try:
                cart = cart_service.add_item(db, user, dish_id, max(1, quantity))
            except HTTPException as exc:
                raise _fail(exc)
            return cart_service.cart_payload(db, cart)
        finally:
            db.close()

    @mcp.tool(name="view_cart")
    def view_cart() -> dict:
        """Show the current cart with line totals."""
        db = _session()
        try:
            user = current_user(db)
            return cart_service.cart_payload(db, cart_service.get_open_cart(db, user))
        finally:
            db.close()

    @mcp.tool(name="preview_order")
    def preview_order() -> dict:
        """Price the cart and return a confirmation id. Nothing is ordered yet."""
        db = _session()
        try:
            user = current_user(db)
            cart = cart_service.get_open_cart(db, user)
            try:
                preview = confirmation_service.build_preview(db, user, cart)
            except HTTPException as exc:
                raise _fail(exc)
            confirmation = confirmation_service.create_confirmation(db, user, cart)
            preview["confirmation_id"] = confirmation.id
            preview["expires_in_seconds"] = 600
            preview["next_step"] = "Ask the user to confirm, then call place_order with this id."
            return preview
        finally:
            db.close()

    @mcp.tool(name="place_order")
    def place_order(confirmation_id: str, confirm_high_value: bool = False) -> dict:
        """Place the order. Requires the confirmation id from preview_order.

        Args:
            confirmation_id: the id preview_order returned, valid for ten minutes and single use.
            confirm_high_value: set true only after the user has agreed to a total above Rs 2000.
        """
        db = _session()
        try:
            user = current_user(db)
            try:
                order = order_service.place_order(db, user, confirmation_id, confirm_high_value)
            except HTTPException as exc:
                raise _fail(exc)
            return order_service.order_payload(db, order)
        finally:
            db.close()

    @mcp.tool(name="track_order")
    def track_order(order_id: str) -> dict:
        """Check where an order is.

        Args:
            order_id: the id place_order returned.
        """
        db = _session()
        try:
            user = current_user(db)
            try:
                return order_service.track_order(db, user, order_id)
            except HTTPException as exc:
                raise _fail(exc)
        finally:
            db.close()

    @mcp.tool(name="cancel_order")
    def cancel_order(order_id: str) -> dict:
        """Cancel an order that has not left the restaurant yet.

        Args:
            order_id: the id place_order returned.
        """
        db = _session()
        try:
            user = current_user(db)
            try:
                return order_service.cancel_order(db, user, order_id)
            except HTTPException as exc:
                raise _fail(exc)
        finally:
            db.close()
