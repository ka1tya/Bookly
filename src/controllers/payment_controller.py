from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from src.controllers.order_controller import OrderOut
from src.db import get_db
from src.services import payment_service

class AddItemIn(BaseModel):
    book_id: int
    quantity: int

class AddItemsIn(BaseModel):
    items: list[AddItemIn]
    payment_method: str

class CashPaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    order_id: int
    amount: Decimal
    method: str
    status: str

class PaymentListOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    order_id: int
    amount: Decimal
    date: date
    method: str
    status: str

class OrderLineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    title: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal

class MonthlyReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    month: date
    method: str
    payments_count: int
    total_amount: Decimal
    cumulative_amount: Decimal
    place: int

router = APIRouter(tags=["Платежі"])

@router.post("/orders/{order_id}/items", response_model=OrderOut)
def add_items(order_id: int, data: AddItemsIn, session=Depends(get_db)):
    items = [item.model_dump() for item in data.items]
    return payment_service.add_items_to_order(session, order_id, items, data.payment_method)

@router.post("/orders/{order_id}/payment/confirm-cash", response_model=CashPaymentOut)
def confirm_cash(order_id: int, session=Depends(get_db)):
    return payment_service.confirm_cash_payment(session, order_id)

@router.delete("/orders/{order_id}/items/{book_id}", response_model=OrderOut)
def remove_item(order_id: int, book_id: int, session=Depends(get_db)):
    return payment_service.remove_order_item(session, order_id, book_id)

@router.get("/payments", response_model=list[PaymentListOut])
def payments_by_status_and_method(status: str, method: str, page: int = 1, page_size: int = 10, session=Depends(get_db)):
    return payment_service.find_payments(session, status, method, page, page_size)

@router.get("/payments/report", response_model=list[MonthlyReportOut])
def monthly_payments_report(session=Depends(get_db)):
    return payment_service.monthly_report(session)

@router.get("/orders/{order_id}/items", response_model=list[OrderLineOut])
def order_items_with_titles(order_id: int, session=Depends(get_db)):
    return payment_service.order_items_with_titles(session, order_id)
