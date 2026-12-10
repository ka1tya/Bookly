import pytest
from fastapi.testclient import TestClient
from src.app import app
from src.db import get_db
from src.models.constants import ORDER_ASSEMBLING, ORDER_NEW, PAYMENT_CARD, PAYMENT_PENDING

pytestmark = pytest.mark.integration

@pytest.fixture
def client(session):
    app.dependency_overrides[get_db] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()

NEW_ORDER = {
    "customer_id": 1,
    "address_id": 1,
    "items": [{"book_id": 1, "quantity": 2}],
    "payment_method": PAYMENT_CARD,
}

def test_create_order(client):
    response = client.post("/orders", json=NEW_ORDER)

    assert response.status_code == 201
    order = response.json()
    assert order["status"] == ORDER_NEW
    assert order["items"] == [{"book_id": 1, "quantity": 2, "unit_price": "350.00"}]
    assert order["payment"]["amount"] == "700.00"
    assert order["payment"]["status"] == PAYMENT_PENDING

def test_create_order_bad_quantity(client):
    response = client.post("/orders", json={**NEW_ORDER, "items": [{"book_id": 1, "quantity": 11}]})

    assert response.status_code == 400

def test_create_order_other_customer_address(client):
    response = client.post("/orders", json={**NEW_ORDER, "address_id": 3})

    assert response.status_code == 409

def test_create_order_missing_customer(client):
    response = client.post("/orders", json={**NEW_ORDER, "customer_id": 999})

    assert response.status_code == 404

def test_create_order_missing_field(client):
    response = client.post("/orders", json={"customer_id": 1})

    assert response.status_code == 422

def test_change_status(client):
    response = client.patch("/orders/4/status", json={"status": ORDER_ASSEMBLING})

    assert response.status_code == 200
    assert response.json() == {"id": 4, "status": ORDER_ASSEMBLING}

def test_change_status_not_allowed(client):
    response = client.patch("/orders/1/status", json={"status": ORDER_NEW})

    assert response.status_code == 409

def test_change_status_missing_order(client):
    assert client.patch("/orders/999/status", json={"status": ORDER_ASSEMBLING}).status_code == 404

def test_delete_cancelled_order(client):
    assert client.delete("/orders/5").status_code == 204
    assert client.delete("/orders/5").status_code == 404

def test_delete_not_cancelled_order(client):
    assert client.delete("/orders/4").status_code == 409

def test_customer_orders(client):
    response = client.get("/customers/1/orders")

    assert response.status_code == 200
    assert [order["id"] for order in response.json()] == [2, 1]

def test_customer_orders_unknown_status(client):
    assert client.get("/customers/1/orders", params={"status": "загублено"}).status_code == 400

def test_search_authors(client):
    response = client.get("/authors", params={"name": "ко"})

    assert response.status_code == 200
    assert "Костенко" in [author["last_name"] for author in response.json()]

def test_orders_audit(client):
    response = client.get("/orders/audit")

    assert response.status_code == 200
    assert response.json() == []
