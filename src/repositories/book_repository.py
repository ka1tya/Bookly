from sqlalchemy import exists, insert, select
from sqlalchemy.exc import IntegrityError

from src.models import Author, Book, OrderItem, book_category


def get_author(session, author_id):
    return session.get(Author, author_id)


def lock_book(session, book_id, nowait=False):
    return session.get(Book, book_id, with_for_update={"nowait": nowait}, populate_existing=True)


def insert_book(session, author_id, title, published_year, price):
    query = (
        insert(Book)
        .values(author_id=author_id, title=title, published_year=published_year, price=price)
        .returning(Book.id)
    )
    try:
        return session.scalar(query)
    except IntegrityError:
        return None


def add_categories(session, book_id, category_ids):
    rows = [{"book_id": book_id, "category_id": c} for c in category_ids]
    try:
        session.execute(insert(book_category), rows)
    except IntegrityError:
        return False
    return True


def load_book(session, book_id):
    book = session.get(Book, book_id)
    session.refresh(book, ["author", "categories"])
    return book


def set_price(book, price):
    book.price = price


def in_orders(session, book_id):
    return session.scalar(select(exists().where(OrderItem.book_id == book_id)))


def delete_book(session, book):
    try:
        book.categories.clear()
        session.flush()
        session.delete(book)
        session.flush()
    except IntegrityError:
        return False
    return True


def get_prices(session, book_ids):
    rows = session.execute(select(Book.id, Book.price).where(Book.id.in_(book_ids))).all()
    return {book_id: price for book_id, price in rows}
