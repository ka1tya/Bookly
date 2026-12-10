from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from src.db import get_db
from src.services import order_service

class OrderItemIn(BaseModel):
    book_id: int
    quantity: int

class OrderIn(BaseModel):
    customer_id: int
    address_id: int
    items: list[OrderItemIn]
    payment_method: str

class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    book_id: int
    quantity: int
    unit_price: Decimal

class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    amount: Decimal
    method: str
    status: str

class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    address_id: int
    date: date
    status: str
    items: list[OrderItemOut]
    payment: PaymentOut | None

class OrderStatusIn(BaseModel):
    status: str

class OrderStatusOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: str

class AuthorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    first_name: str
    last_name: str

class CustomerOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    date: date
    status: str
    city: str
    street: str

class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    order_id: int
    status: str
    items_count: int
    items_total: Decimal
    paid_amount: Decimal | None
    method: str | None
    payment_status: str | None
    empty_order: bool
    no_payment: bool
    amount_mismatch: bool
    cash_paid_early: bool

router = APIRouter(tags=["Замовлення"])

@router.post("/orders", status_code=201, response_model=OrderOut)
def create_order(data: OrderIn, session=Depends(get_db)):
    items = [item.model_dump() for item in data.items]
    return order_service.create_order(session, data.customer_id, data.address_id, items, data.payment_method)

@router.patch("/orders/{order_id}/status", response_model=OrderStatusOut)
def change_order_status(order_id: int, data: OrderStatusIn, session=Depends(get_db)):
    return order_service.change_order_status(session, order_id, data.status)

@router.delete("/orders/{order_id}", status_code=204)
def delete_cancelled_order(order_id: int, session=Depends(get_db)):
    order_service.delete_cancelled_order(session, order_id)

@router.get("/orders/audit", response_model=list[AuditOut])
def orders_audit(session=Depends(get_db)):
    return order_service.audit_orders(session)

@router.get("/customers/{customer_id}/orders", response_model=list[CustomerOrderOut])
def customer_orders(customer_id: int, status: str | None = None, page: int = 1, page_size: int = 10,
                    session=Depends(get_db)):
    return order_service.find_customer_orders(session, customer_id, status, page, page_size)

@router.get("/authors", response_model=list[AuthorOut])
def search_authors(name: str, page: int = 1, page_size: int = 10, session=Depends(get_db)):
    return order_service.find_authors(session, name, page, page_size)
