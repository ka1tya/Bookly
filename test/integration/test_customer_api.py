import pytest
from src.models.constants import ORDER_NEW, ORDER_SHIPPED

pytestmark = pytest.mark.integration

NEW_CUSTOMER = {
    "first_name": "Аврора",
    "last_name": "Шевчук",
    "email": "avrora@gmail.com",
    "phone": "+380991112233",
    "addresses": [{"country": "Україна", "city": "Львів", "street": "вул. Городоцька 5"}],
}

def test_register(client):
    response = client.post("/customers", json=NEW_CUSTOMER)

    assert response.status_code == 201
    assert response.json()["addresses"][0]["city"] == "Львів"

def test_register_duplicate_email(client):
    response = client.post("/customers", json={**NEW_CUSTOMER, "email": "DIVA@gmail.com"})

    assert response.status_code == 409

def test_register_bad_phone(client):
    response = client.post("/customers", json={**NEW_CUSTOMER, "phone": "12345"})

    assert response.status_code == 400
    assert response.json()["detail"] == "Некоректний телефон"

def test_register_missing_field(client):
    response = client.post("/customers", json={"first_name": "Аврора"})

    assert response.status_code == 422

def test_delete_customer(client, make_customer):
    customer = make_customer()

    assert client.delete(f"/customers/{customer.id}").status_code == 204
    assert client.delete(f"/customers/{customer.id}").status_code == 404

def test_delete_customer_with_orders(client):
    response = client.delete("/customers/1")

    assert response.status_code == 409

def test_change_order_address(client, make_order, make_address):
    order = make_order(status=ORDER_NEW)
    new_address = make_address(customer=order.address.customer)

    response = client.patch(f"/orders/{order.id}/address", json={"address_id": new_address.id})

    assert response.status_code == 200
    assert response.json()["address_id"] == new_address.id

def test_change_address_shipped_order(client, make_order, make_address):
    order = make_order(status=ORDER_SHIPPED)
    new_address = make_address(customer=order.address.customer)

    response = client.patch(f"/orders/{order.id}/address", json={"address_id": new_address.id})

    assert response.status_code == 409

def test_find_customer(client):
    response = client.get("/customers", params={"email": "Diva@Gmail.com"})

    assert response.status_code == 200
    assert response.json()["last_name"] == "Іваненко"

def test_find_missing_customer(client):
    response = client.get("/customers", params={"email": "nobody@gmail.com"})

    assert response.status_code == 404

def test_addresses_in_city(client):
    response = client.get("/addresses", params={"city": "Київ"})

    assert response.status_code == 200
    assert [row["street"] for row in response.json()] == ["вул. Борщагівська 14", "просп. Берестейський 25"]

def test_addresses_bad_limit(client):
    response = client.get("/addresses", params={"city": "Київ", "limit": 0})

    assert response.status_code == 422

def test_sales_by_city(client):
    response = client.get("/reports/sales-by-city")

    assert response.status_code == 200
    assert [row["city"] for row in response.json()] == ["Київ", "Одеса", "Нью-Йорк"]
    assert response.json()[0]["revenue"] == "950.00"
