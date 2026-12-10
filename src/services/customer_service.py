import re
from src.models.constants import ACTIVE_STATUSES
from src.repositories import customer_repository
from src.repositories.transaction import cancel, save
from src.services.errors import ConflictError, NotFoundError, OrderStatusError, ValidationError

EMAIL_PATTERN = r"[\w.+-]+@[\w-]+(\.[\w-]+)+"

def validate_customer(first_name, last_name, email, phone):
    if not first_name or not last_name:
        raise ValidationError("Ім'я та прізвище обов'язкові")
    if not re.fullmatch(EMAIL_PATTERN, email):
        raise ValidationError("Некоректний email")
    digits = phone.removeprefix("+")
    if not digits.isdigit() or not 10 <= len(digits) <= 15:
        raise ValidationError("Некоректний телефон")

def validate_address(address):
    for field in ["country", "city", "street"]:
        if not address.get(field):
            raise ValidationError(f"У адресі не заповнено поле {field}")

def register_customer(session, first_name, last_name, email, phone, addresses):
    validate_customer(first_name, last_name, email, phone)
    if not addresses:
        raise ValidationError("Потрібна хоча б одна адреса доставки")
    for address in addresses:
        validate_address(address)

    if customer_repository.find_by_email(session, email):
        raise ConflictError("Клієнт з таким email уже існує")

    try:
        customer = customer_repository.create_customer(session, first_name, last_name, email, phone, addresses)
        if customer is None:
            raise ConflictError("Клієнт з таким email або телефоном уже існує")
        save(session)
    except Exception:
        cancel(session)
        raise
    return customer

def check_address_owner(session, address_id, customer_id):
    address = customer_repository.get_address(session, address_id)
    if address is None:
        raise NotFoundError("Адресу не знайдено")
    if address.customer_id != customer_id:
        raise ConflictError("Адреса належить іншому клієнту")
    return address

def change_order_address(session, order_id, address_id):
    try:
        order = customer_repository.lock_order(session, order_id)
        if order is None:
            raise NotFoundError("Замовлення не знайдено")
        if order.status not in ACTIVE_STATUSES:
            raise OrderStatusError(f"Замовлення має статус \"{order.status}\", адресу змінити вже не можна")
        current_address = customer_repository.get_address(session, order.address_id)
        check_address_owner(session, address_id, current_address.customer_id)
        customer_repository.update_order_address(session, order, address_id)
        save(session)
        return order
    except Exception:
        cancel(session)
        raise

def delete_customer(session, customer_id):
    customer = customer_repository.get_customer(session, customer_id)
    if customer is None:
        raise NotFoundError("Клієнта не знайдено")
    try:
        if not customer_repository.delete_customer(session, customer):
            raise ConflictError("Клієнта, який має замовлення, видалити не можна")
        save(session)
    except Exception:
        cancel(session)
        raise

def find_customer(session, email):
    customer = customer_repository.find_by_email(session, email)
    if customer is None:
        raise NotFoundError("Клієнта не знайдено")
    return customer

def find_addresses_in_city(session, city, limit=10, offset=0):
    return customer_repository.addresses_in_city(session, city, limit, offset)

def city_sales_report(session):
    return customer_repository.sales_by_city(session)
