import pytest

pytestmark = pytest.mark.integration

THRILLER = 6

NEW_BOOK = {
    "author_id": 4,
    "title": "Інкрустації",
    "published_year": 1994,
    "price": "150.00",
    "category_ids": [4, 7],
}

def titles(response):
    return [book["title"] for book in response.json()]

def test_create_book(client):
    response = client.post("/books", json=NEW_BOOK)

    assert response.status_code == 201
    book = response.json()
    assert book["price"] == "150.00"
    assert book["author"]["last_name"] == "Костенко"
    assert sorted(c["category_name"] for c in book["categories"]) == ["Поезія", "Романтика"]

def test_create_book_no_author(client):
    response = client.post("/books", json={**NEW_BOOK, "author_id": 999})

    assert response.status_code == 404

def test_create_book_empty_title(client):
    response = client.post("/books", json={**NEW_BOOK, "title": "   "})

    assert response.status_code == 400
    assert response.json()["detail"] == "Назва книги не може бути порожньою"

def test_create_book_missing_field(client):
    response = client.post("/books", json={"title": "Інкрустації"})

    assert response.status_code == 422

def test_change_price(client):
    response = client.patch("/books/3/price", json={"price": "500.00"})

    assert response.status_code == 200
    assert response.json()["price"] == "500.00"

def test_change_price_too_much(client):
    response = client.patch("/books/3/price", json={"price": "1000.00"})

    assert response.status_code == 400

def test_change_price_no_book(client):
    response = client.patch("/books/999/price", json={"price": "100.00"})

    assert response.status_code == 404

def test_delete_book(client):
    assert client.delete("/books/3").status_code == 204
    assert client.delete("/books/3").status_code == 404

def test_delete_book_in_orders(client):
    response = client.delete("/books/1")

    assert response.status_code == 409

def test_search_books(client):
    response = client.get("/books", params={"title": "во"})

    assert response.status_code == 200
    assert titles(response) == ["Вбивство у Східному експресі", "Воно"]

def test_search_wrong_page(client):
    response = client.get("/books", params={"title": "во", "page": 0})

    assert response.status_code == 400

def test_category_books(client):
    response = client.get(f"/categories/{THRILLER}/books", params={"max_price": 420})

    assert response.status_code == 200
    assert titles(response) == ["Воно", "Бійцівський клуб"]

def test_revenue_ranking(client):
    response = client.get("/books/ranking")

    assert response.status_code == 200
    assert response.json()[0] == {
        "category_name": "Детектив",
        "title": "Вбивство у Східному експресі",
        "sold": 1,
        "revenue": "260.00",
        "place": 1,
    }
