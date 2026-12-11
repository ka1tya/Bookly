from decimal import Decimal
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from src.db import get_db
from src.services import customer_service

class AddressIn(BaseModel):
    country: str
    city: str
    street: str
    postal_code: str | None = None

class AddressOut(AddressIn):
    model_config = ConfigDict(from_attributes=True)
    id: int

class CustomerIn(BaseModel):
    first_name: str
    last_name: str
    email: str
    phone: str
    addresses: list[AddressIn]

class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    first_name: str
    last_name: str
    email: str
    phone: str
    addresses: list[AddressOut]

class OrderAddressIn(BaseModel):
    address_id: int

class OrderAddressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    address_id: int
    status: str

class CityAddressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    first_name: str
    last_name: str
    phone: str
    street: str
    postal_code: str | None

class CitySalesOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    city: str
    customers: int
    orders: int
    revenue: Decimal
    average_order: Decimal
    revenue_share: Decimal

router = APIRouter(tags=["Клієнти"])

@router.post("/customers", status_code=201, response_model=CustomerOut)
def register_customer(data: CustomerIn, session=Depends(get_db)):
    addresses = [address.model_dump() for address in data.addresses]
    return customer_service.register_customer(
        session, data.first_name, data.last_name, data.email, data.phone, addresses
    )

@router.delete("/customers/{customer_id}", status_code=204)
def delete_customer(customer_id: int, session=Depends(get_db)):
    customer_service.delete_customer(session, customer_id)

@router.patch("/orders/{order_id}/address", response_model=OrderAddressOut)
def change_order_address(order_id: int, data: OrderAddressIn, session=Depends(get_db)):
    return customer_service.change_order_address(session, order_id, data.address_id)

@router.get("/customers", response_model=CustomerOut)
def find_customer(email: str, session=Depends(get_db)):
    return customer_service.find_customer(session, email)

@router.get("/addresses", response_model=list[CityAddressOut])
def addresses_in_city(city: str, limit: int = Query(10, ge=1, le=100), offset: int = Query(0, ge=0),
                      session=Depends(get_db)):
    return customer_service.find_addresses_in_city(session, city, limit, offset)

@router.get("/reports/sales-by-city", response_model=list[CitySalesOut])
def sales_by_city(session=Depends(get_db)):
    return customer_service.city_sales_report(session)
