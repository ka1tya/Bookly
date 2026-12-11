from psycopg.errors import LockNotAvailable
from sqlalchemy.exc import OperationalError
from src.models.constants import ORDER_NEW, ORDER_RECEIVED, PAYMENT_CASH, PAYMENT_METHODS, PAYMENT_PAID, PAYMENT_PENDING
from src.repositories import payment_queries, payment_repository as repo
from src.services.errors import ConflictError, LockedError, NotFoundError, OrderStatusError, ValidationError

MIN_QUANTITY = 1
MAX_QUANTITY = 10

def validate_items(items, method):
    if method not in PAYMENT_METHODS:
        raise ValidationError(f"Невідомий спосіб оплати: {method}")
    if not items:
        raise ValidationError("Потрібна хоча б одна позиція")
    for item in items:
        if not isinstance(item, dict):
            raise ValidationError("Позиція має бути словником з book_id і quantity")
        book_id = item.get("book_id")
        if not isinstance(book_id, int) or isinstance(book_id, bool):
            raise ValidationError("Потрібен цілий book_id")
        quantity = item.get("quantity")
        if not isinstance(quantity, int) or isinstance(quantity, bool) or not MIN_QUANTITY <= quantity <= MAX_QUANTITY:
            raise ValidationError(f"Кількість має бути від {MIN_QUANTITY} до {MAX_QUANTITY}")

def add_items(session, order, items):
    for item in items:
        book = repo.get_book(session, item["book_id"])
        if book is None:
            raise NotFoundError(f"Книгу {item['book_id']} не знайдено")
        if repo.add_order_item(session, order.id, book.id, item["quantity"], book.price) is None:
            raise ConflictError("Така книга вже є в замовленні або повторюється в списку")

def create_pending_payment(session, order, method):
    total = repo.items_total(session, order.id)
    payment = repo.get_payment(session, order.id)
    if payment is None:
        payment = repo.add_payment(session, order.id, total, method, PAYMENT_PENDING)
        if payment is None:
            raise ConflictError("Платіж для цього замовлення вже існує")
    elif payment.status != PAYMENT_PENDING:
        raise ConflictError("Платіж уже оплачено, суму змінити не можна")
    else:
        repo.set_payment_details(payment, total, method)
    return payment

def add_items_to_order(session, order_id, items, method):
    validate_items(items, method)
    try:
        order = repo.get_order_for_update(session, order_id)
        if order is None:
            raise NotFoundError("Замовлення не знайдено")
        if order.status != ORDER_NEW:
            raise OrderStatusError(f"Замовлення має статус \"{order.status}\", позиції додати вже не можна")
        add_items(session, order, items)
        create_pending_payment(session, order, method)
        session.commit()
    except Exception:
        session.rollback()
        raise
    repo.refresh_order(session, order)
    return order

def confirm_cash_payment(session, order_id):
    try:
        order = repo.get_order_for_update(session, order_id)
        if order is None:
            raise NotFoundError("Замовлення не знайдено")
        payment = repo.get_payment_for_update(session, order_id)
        if payment is None:
            raise NotFoundError("Платіж не знайдено")
        if payment.method != PAYMENT_CASH:
            raise ConflictError("Підтвердити вручну можна лише оплату готівкою")
        if payment.status != PAYMENT_PENDING:
            raise ConflictError(f"Платіж має статус \"{payment.status}\", підтвердити його не можна")
        if order.status != ORDER_RECEIVED:
            raise OrderStatusError("Готівку можна підтвердити лише після того, як замовлення отримано")
        repo.set_payment_status(payment, PAYMENT_PAID)
        session.commit()
        return payment
    except OperationalError as e:
        session.rollback()
        if isinstance(e.orig, LockNotAvailable):
            raise LockedError("Замовлення зараз змінює інший користувач")
        raise
    except Exception:
        session.rollback()
        raise

def remove_order_item(session, order_id, book_id):
    try:
        order = repo.get_order_for_update(session, order_id)
        if order is None:
            raise NotFoundError("Замовлення не знайдено")
        if order.status != ORDER_NEW:
            raise OrderStatusError(f"Замовлення має статус \"{order.status}\", позицію видалити вже не можна")
        item = repo.get_order_item(session, order_id, book_id)
        if item is None:
            raise NotFoundError("Такої позиції в замовленні немає")
        if repo.count_order_items(session, order_id) == 1:
            raise ValidationError("Остання позиція: замовлення не може бути порожнім")
        repo.delete_order_item(session, order_id, book_id)
        payment = repo.get_payment_for_update(session, order_id)
        if payment is not None:
            if payment.status != PAYMENT_PENDING:
                raise ConflictError("Платіж уже оплачено, суму змінити не можна")
            repo.set_payment_amount(payment, repo.items_total(session, order_id))
        session.commit()
        return order
    except Exception:
        session.rollback()
        raise

def find_payments(session, status, method, page=1, page_size=10):
    return payment_queries.payments_by_status_and_method(session, status, method, page, page_size)

def order_items_with_titles(session, order_id):
    return payment_queries.order_items_with_titles(session, order_id)

def monthly_report(session):
    return payment_queries.monthly_payments_report(session)
