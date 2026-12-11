import pytest
from src.models.constants import ORDER_NEW, ORDER_RECEIVED, PAYMENT_CARD, PAYMENT_CASH, PAYMENT_PAID, PAYMENT_PENDING

pytestmark = pytest.mark.integration

def test_add_items(client):
    response = client.post("/orders/4/items", json={"items": [{"book_id": 1, "quantity": 2}], "payment_method": PAYMENT_CARD})

    assert response.status_code == 200
    order = response.json()
    assert {item["book_id"]: item["quantity"] for item in order["items"]} == {6: 1, 1: 2}
    assert order["payment"]["amount"] == "960.00"
    assert order["payment"]["method"] == PAYMENT_CARD
    assert order["payment"]["status"] == PAYMENT_PENDING

def test_add_items_bad_quantity(client):
    response = client.post("/orders/4/items", json={"items": [{"book_id": 1, "quantity": 11}], "payment_method": PAYMENT_CARD})

    assert response.status_code == 400

def test_add_items_missing_book(client):
    response = client.post("/orders/4/items", json={"items": [{"book_id": 999, "quantity": 1}], "payment_method": PAYMENT_CARD})

    assert response.status_code == 404

def test_add_items_missing_order(client):
    response = client.post("/orders/999/items", json={"items": [{"book_id": 1, "quantity": 1}], "payment_method": PAYMENT_CARD})

    assert response.status_code == 404

def test_add_items_book_already_in_order(client):
    response = client.post("/orders/4/items", json={"items": [{"book_id": 6, "quantity": 1}], "payment_method": PAYMENT_CASH})

    assert response.status_code == 409

def test_add_items_not_new_order(client):
    response = client.post("/orders/1/items", json={"items": [{"book_id": 1, "quantity": 1}], "payment_method": PAYMENT_CARD})

    assert response.status_code == 409

def test_add_items_missing_field(client):
    assert client.post("/orders/4/items", json={"items": []}).status_code == 422

def test_confirm_cash(client, make_order, make_payment):
    order = make_order(status=ORDER_RECEIVED)
    make_payment(order, method=PAYMENT_CASH)

    response = client.post(f"/orders/{order.id}/payment/confirm-cash")

    assert response.status_code == 200
    assert response.json()["status"] == PAYMENT_PAID

def test_confirm_cash_before_received(client):
    assert client.post("/orders/4/payment/confirm-cash").status_code == 409

def test_confirm_cash_card_payment(client):
    assert client.post("/orders/1/payment/confirm-cash").status_code == 409

def test_confirm_cash_missing_payment(client, make_order):
    order = make_order(status=ORDER_RECEIVED)

    assert client.post(f"/orders/{order.id}/payment/confirm-cash").status_code == 404

def test_remove_item(client, make_order, make_book, make_order_item, make_payment):
    order = make_order()
    book1, book2 = make_book(), make_book()
    make_order_item(order, book1, quantity=1)
    make_order_item(order, book2, quantity=1)
    make_payment(order, amount=2 * book1.price)

    response = client.delete(f"/orders/{order.id}/items/{book1.id}")

    assert response.status_code == 200
    assert [item["book_id"] for item in response.json()["items"]] == [book2.id]

def test_remove_last_item(client):
    assert client.delete("/orders/4/items/6").status_code == 400

def test_remove_missing_item(client):
    assert client.delete("/orders/4/items/1").status_code == 404

def test_remove_item_not_new_order(client):
    assert client.delete("/orders/1/items/1").status_code == 409

def test_payments_by_status_and_method(client):
    response = client.get("/payments", params={"status": PAYMENT_PENDING, "method": PAYMENT_CASH})

    assert response.status_code == 200
    assert [payment["id"] for payment in response.json()] == [4, 2]

def test_payments_pagination(client):
    response = client.get("/payments", params={"status": PAYMENT_PENDING, "method": PAYMENT_CASH, "page": 2, "page_size": 1})

    assert [payment["id"] for payment in response.json()] == [2]

def test_payments_unknown_status(client):
    assert client.get("/payments", params={"status": "невідомо", "method": PAYMENT_CASH}).status_code == 400

def test_payments_bad_page(client):
    assert client.get("/payments", params={"status": PAYMENT_PENDING, "method": PAYMENT_CASH, "page": 0}).status_code == 400

def test_payments_missing_param(client):
    assert client.get("/payments", params={"status": PAYMENT_PENDING}).status_code == 422

def test_order_items_with_titles(client):
    response = client.get("/orders/2/items")

    assert response.status_code == 200
    assert response.json() == [{"title": response.json()[0]["title"], "quantity": 2, "unit_price": "300.00", "line_total": "600.00"}]

def test_order_items_with_titles_missing_order(client):
    assert client.get("/orders/999/items").status_code == 404

def test_monthly_payments_report(client):
    response = client.get("/payments/report")

    assert response.status_code == 200
    rows = response.json()
    assert rows
    assert set(rows[0]) == {"month", "method", "payments_count", "total_amount", "cumulative_amount", "place"}
