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

class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    order_id: int
    amount: Decimal
    method: str
    status: str

router = APIRouter(tags=["Платежі"])

@router.post("/orders/{order_id}/items", response_model=OrderOut)
def add_items(order_id: int, data: AddItemsIn, session=Depends(get_db)):
    items = [item.model_dump() for item in data.items]
    return payment_service.add_items_to_order(session, order_id, items, data.payment_method)

@router.post("/orders/{order_id}/payment/confirm-cash", response_model=PaymentOut)
def confirm_cash(order_id: int, session=Depends(get_db)):
    return payment_service.confirm_cash_payment(session, order_id)

@router.delete("/orders/{order_id}/items/{book_id}", response_model=OrderOut)
def remove_item(order_id: int, book_id: int, session=Depends(get_db)):
    return payment_service.remove_order_item(session, order_id, book_id)
