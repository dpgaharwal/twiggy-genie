import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_twiggy.db")
os.environ.setdefault("JWT_SECRET", "test-secret")

from fastapi.testclient import TestClient  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def c():
    with TestClient(app) as client:
        yield client


def token_for(c: TestClient, diet="veg", allergens=("peanut",), city="Bengaluru", budget=500):
    response = c.post(
        "/api/eval/token",
        json={"diet": diet, "allergens": list(allergens), "city": city, "budget": budget},
    )
    assert response.status_code == 200, response.text
    return response.json()["token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_healthz(c):
    assert c.get("/healthz").json()["status"] == "ok"


def test_eval_token_and_menu(c):
    token = token_for(c)
    response = c.get("/api/restaurants/R001/menu", headers=auth(token))
    assert response.status_code == 200
    dishes = response.json()["dishes"]
    assert dishes, "R001 should have a menu"
    assert any(d["id"] == "D0001" for d in dishes)


def test_search_filters_city(c):
    token = token_for(c)
    response = c.get("/api/restaurants", params={"city": "Pune", "limit": 5}, headers=auth(token))
    assert response.status_code == 200
    for restaurant in response.json()["restaurants"]:
        assert restaurant["city"] == "Pune"


def test_cart_rejects_allergen(c):
    token = token_for(c, diet="veg", allergens=("peanut",))
    menu = c.get("/api/restaurants/R001/menu", headers=auth(token)).json()["dishes"]
    blocked = [d for d in menu if not d["allowed"]]
    if blocked:
        response = c.post("/api/cart/items", json={"dish_id": blocked[0]["id"]}, headers=auth(token))
        assert response.status_code == 400
        assert "peanut" in response.text.lower() or "not vegetarian" in response.text.lower()


def test_preview_then_place_order(c):
    token = token_for(c, diet="nonveg", allergens=(), budget=900)
    menu = c.get("/api/restaurants/R001/menu", headers=auth(token)).json()["dishes"]
    allowed = [d for d in menu if d["allowed"]][:2]
    assert allowed
    for dish in allowed:
        assert c.post("/api/cart/items", json={"dish_id": dish["id"]}, headers=auth(token)).status_code == 200

    preview = c.post("/api/orders/preview", headers=auth(token))
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["confirmation_id"]
    assert body["total"] == body["subtotal"] + body["delivery_fee"]

    placed = c.post("/api/orders", json={"confirmation_id": body["confirmation_id"]}, headers=auth(token))
    assert placed.status_code == 200, placed.text
    order = placed.json()
    assert order["status"] in ("PLACED", "ACCEPTED")

    again = c.post("/api/orders", json={"confirmation_id": body["confirmation_id"]}, headers=auth(token))
    assert again.status_code == 400

    tracked = c.get(f"/api/orders/{order['order_id']}", headers=auth(token))
    assert tracked.status_code == 200
    assert tracked.json()["status"]


def test_place_without_confirmation_fails(c):
    token = token_for(c, diet="nonveg", allergens=())
    menu = c.get("/api/restaurants/R001/menu", headers=auth(token)).json()["dishes"]
    c.post("/api/cart/items", json={"dish_id": menu[0]["id"]}, headers=auth(token))
    response = c.post("/api/orders", json={"confirmation_id": "made-up"}, headers=auth(token))
    assert response.status_code == 400
