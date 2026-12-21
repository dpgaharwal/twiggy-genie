import json
from pathlib import Path

from sqlalchemy.orm import Session

from .db import SessionLocal
from .models import Dish, Restaurant

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_rows(name: str) -> list[dict]:
    with open(DATA_DIR / name, encoding="utf-8") as handle:
        return json.load(handle)


def seed(db: Session) -> dict:
    restaurants = load_rows("restaurants.json")
    dishes = load_rows("dishes.json")

    existing = {row.id for row in db.query(Restaurant.id).all()}
    for row in restaurants:
        if row["id"] in existing:
            continue
        db.add(
            Restaurant(
                id=row["id"],
                name=row["name"],
                city=row["city"],
                cuisine=row["cuisine"],
                description=row.get("description", ""),
                lat=float(row["lat"]),
                lng=float(row["lng"]),
                rating=float(row.get("rating", 0)),
                open_hours=row.get("open_hours", "09:00-23:00"),
                is_open=bool(row.get("is_open", True)),
                price_band=int(row.get("price_band", 2)),
            )
        )

    existing_dishes = {row.id for row in db.query(Dish.id).all()}
    for row in dishes:
        if row["id"] in existing_dishes:
            continue
        db.add(
            Dish(
                id=row["id"],
                restaurant_id=row["restaurant_id"],
                name=row["name"],
                veg_type=row.get("veg_type", "veg"),
                jain_friendly=bool(row.get("jain_friendly", False)),
                spice_level=int(row.get("spice_level", 2)),
                allergens=list(row.get("allergens", [])),
                price=int(row["price"]),
                prep_minutes=int(row.get("prep_minutes", 15)),
                rating=float(row.get("rating", 0)),
            )
        )
    db.commit()
    return {"restaurants": len(restaurants), "dishes": len(dishes)}


def seed_if_empty() -> dict:
    db = SessionLocal()
    try:
        if db.query(Restaurant.id).first() is not None:
            return {"skipped": True}
        return seed(db)
    finally:
        db.close()


if __name__ == "__main__":
    print(seed_if_empty())
