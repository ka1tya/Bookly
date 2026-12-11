from datetime import date
from decimal import Decimal, InvalidOperation

from psycopg.errors import LockNotAvailable
from sqlalchemy.exc import OperationalError

from src.repositories import book_queries
from src.repositories.book_repository import (
    add_categories, delete_book, get_author, get_prices, in_orders, insert_book, load_book, lock_book, set_price
)
from src.services.book_errors import BookInOrdersError
from src.services.errors import ConflictError, LockedError, NotFoundError, ValidationError


def to_decimal(value):
    try:
        price = Decimal(str(value))
    except InvalidOperation:
        raise ValidationError("Ціна має бути числом")
    if not price.is_finite():
        raise ValidationError("Ціна має бути числом")
    return price


def validate_book(title, year, price, category_ids):
    if not isinstance(title, str) or not title.strip():
        raise ValidationError("Назва книги не може бути порожньою")
    if len(title.strip()) > 200:
        raise ValidationError("Назва книги задовга")
    if not isinstance(year, int) or year < 1 or year > date.today().year:
        raise ValidationError("Некоректний рік видання")
    price = to_decimal(price)
    if price < 0:
        raise ValidationError("Ціна не може бути від'ємною")
    if not category_ids:
        raise ValidationError("Потрібна хоча б одна категорія")
    if len(set(category_ids)) != len(category_ids):
        raise ValidationError("Категорії в списку повторюються")
    return price


def create_book_with_categories(session, author_id, title, published_year, price, category_ids):
    price = validate_book(title, published_year, price, category_ids)
    try:
        if get_author(session, author_id) is None:
            raise NotFoundError("Автора не знайдено")

        book_id = insert_book(session, author_id, title.strip(), published_year, price)
        if book_id is None:
            raise ConflictError("Не вдалося зберегти книгу")

        if not add_categories(session, book_id, category_ids):
            raise NotFoundError("Категорію не знайдено")

        session.commit()
    except Exception:
        session.rollback()
        raise
    return load_book(session, book_id)


def check_new_price(old, new):
    new = to_decimal(new)
    if new <= 0:
        raise ValidationError("Ціна має бути більшою за 0")
    if new == old:
        raise ValidationError("Нова ціна така сама, як поточна")
    if abs(new - old) > old / 2:
        raise ValidationError("Ціну можна змінити не більше ніж на 50%")
    return new


def change_book_price(session, book_id, new_price, nowait=False):
    try:
        book = lock_book(session, book_id, nowait)
        if book is None:
            raise NotFoundError("Книгу не знайдено")
        set_price(book, check_new_price(book.price, new_price))
        session.commit()
        return book
    except OperationalError as e:
        session.rollback()
        if isinstance(e.orig, LockNotAvailable):
            raise LockedError("Книгу зараз змінює інший користувач")
        raise
    except Exception:
        session.rollback()
        raise


def delete_book_not_in_orders(session, book_id):
    try:
        book = lock_book(session, book_id)
        if book is None:
            raise NotFoundError("Книгу не знайдено")
        if in_orders(session, book_id):
            raise BookInOrdersError("Книга є в замовленнях, видалити її не можна")
        if not delete_book(session, book):
            raise BookInOrdersError("Книга пов'язана з іншими записами")
        session.commit()
    except Exception:
        session.rollback()
        raise


def get_current_prices(session, book_ids):
    ids = set(book_ids)
    if not ids:
        return {}
    prices = get_prices(session, ids)
    missing = ids - prices.keys()
    if missing:
        raise NotFoundError(f"Книги {sorted(missing)} не знайдено")
    return prices


def find_books(session, title, page=1, page_size=10):
    return book_queries.search_by_title(session, title, page, page_size)


def find_category_books(session, category_id, max_price=None, page=1, page_size=10):
    return book_queries.books_in_category(session, category_id, max_price, page, page_size)


def revenue_ranking(session):
    return book_queries.book_revenue_ranking(session)
