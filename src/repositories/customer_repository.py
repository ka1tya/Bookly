from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from src.models import Address, Customer, OrderItem, Orders
from src.models.constants import ORDER_CANCELLED

def find_by_email(session, email):
    query = select(Customer).where(func.lower(Customer.email) == email.lower())
    return session.scalar(query)

def get_customer(session, customer_id):
    return session.get(Customer, customer_id)

def get_address(session, address_id):
    return session.get(Address, address_id)

def lock_order(session, order_id):
    return session.get(Orders, order_id, with_for_update=True, populate_existing=True)

def create_customer(session, first_name, last_name, email, phone, addresses):
    customer = Customer(first_name=first_name, last_name=last_name, email=email, phone=phone)
    for address in addresses:
        customer.addresses.append(Address(
            country=address["country"],
            city=address["city"],
            street=address["street"],
            postal_code=address.get("postal_code"),
        ))
    try:
        session.add(customer)
        session.flush()
    except IntegrityError:
        return None
    return customer

def update_order_address(session, order, address_id):
    order.address_id = address_id
    session.flush()
    return order

def delete_customer(session, customer):
    try:
        session.delete(customer)
        session.flush()
    except IntegrityError:
        return False
    return True

def addresses_in_city(session, city, limit=10, offset=0):
    query = (
        select(Customer.first_name, Customer.last_name, Customer.phone, Address.street, Address.postal_code)
        .join(Address, Address.customer_id == Customer.id)
        .where(Address.city == city)
        .order_by(Address.street, Address.id)
        .limit(limit)
        .offset(offset)
    )
    return session.execute(query).all()

def sales_by_city(session):
    city_sales = (
        select(
            Address.city,
            func.count(func.distinct(Address.customer_id)).label("customers"),
            func.count(func.distinct(Orders.id)).label("orders"),
            func.sum(OrderItem.quantity * OrderItem.unit_price).label("revenue"),
        )
        .join(Orders, Orders.address_id == Address.id)
        .join(OrderItem, OrderItem.order_id == Orders.id)
        .where(Orders.status != ORDER_CANCELLED)
        .group_by(Address.city)
        .cte("city_sales")
    )
    total_revenue = select(func.sum(city_sales.c.revenue)).scalar_subquery()
    query = (
        select(
            city_sales.c.city,
            city_sales.c.customers,
            city_sales.c.orders,
            city_sales.c.revenue,
            func.round(city_sales.c.revenue / city_sales.c.orders, 2).label("average_order"),
            func.round(100 * city_sales.c.revenue / total_revenue, 1).label("revenue_share"),
        )
        .order_by(city_sales.c.revenue.desc())
    )
    return session.execute(query).all()
