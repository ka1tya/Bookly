from decimal import Decimal

from sqlalchemy import delete, func, insert, select
from sqlalchemy.exc import IntegrityError
from src.models import Book, OrderItem, Orders, Payment

def get_order_for_update(session, order_id):
    return session.get(Orders, order_id, with_for_update=True, populate_existing=True)

def get_payment_for_update(session, order_id):
    query = select(Payment).where(Payment.order_id == order_id).with_for_update()
    return session.scalar(query, execution_options={"populate_existing": True})

def get_payment(session, order_id):
    return session.scalar(select(Payment).where(Payment.order_id == order_id))

def get_book(session, book_id):
    return session.get(Book, book_id)

def get_order_item(session, order_id, book_id):
    return session.get(OrderItem, (order_id, book_id))

def count_order_items(session, order_id):
    query = select(func.count()).select_from(OrderItem).where(OrderItem.order_id == order_id)
    return session.scalar(query)

def items_total(session, order_id) -> Decimal:
    query = select(func.coalesce(func.sum(OrderItem.quantity * OrderItem.unit_price), 0)).where(OrderItem.order_id == order_id)
    return session.scalar(query)

def add_order_item(session, order_id, book_id, quantity, unit_price):
    query = insert(OrderItem).values(order_id=order_id, book_id=book_id, quantity=quantity, unit_price=unit_price).returning(OrderItem)
    try:
        with session.begin_nested():
            return session.scalars(query).one()
    except IntegrityError:
        return None

def delete_order_item(session, order_id, book_id):
    session.execute(delete(OrderItem).where(OrderItem.order_id == order_id, OrderItem.book_id == book_id))

def add_payment(session, order_id, amount, method, status):
    query = insert(Payment).values(order_id=order_id, amount=amount, method=method, status=status).returning(Payment)
    try:
        with session.begin_nested():
            return session.scalars(query, execution_options={"populate_existing": True}).one()
    except IntegrityError:
        return None

def set_payment_amount(payment, amount):
    payment.amount = amount

def set_payment_details(payment, amount, method):
    payment.amount = amount
    payment.method = method

def set_payment_status(payment, status):
    payment.status = status

def refresh_order(session, order):
    session.refresh(order)
