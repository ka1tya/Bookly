from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from src.db import get_db
from src.services import book_service

class BookIn(BaseModel):
    author_id: int
    title: str
    published_year: int
    price: Decimal
    category_ids: list[int]

class AuthorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    first_name: str
    last_name: str

class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    category_name: str

class BookOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    published_year: int | None
    price: Decimal
    author: AuthorOut
    categories: list[CategoryOut]

class PriceIn(BaseModel):
    price: Decimal

class PriceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    price: Decimal

class RankingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    category_name: str
    title: str
    sold: int
    revenue: Decimal
    place: int

router = APIRouter(tags=["Книги"])

@router.post("/books", status_code=201, response_model=BookOut)
def create_book(data: BookIn, session=Depends(get_db)):
    return book_service.create_book_with_categories(
        session, data.author_id, data.title, data.published_year, data.price, data.category_ids
    )

@router.patch("/books/{book_id}/price", response_model=PriceOut)
def change_price(book_id: int, data: PriceIn, session=Depends(get_db)):
    return book_service.change_book_price(session, book_id, data.price)

@router.delete("/books/{book_id}", status_code=204)
def delete_book(book_id: int, session=Depends(get_db)):
    book_service.delete_book_not_in_orders(session, book_id)

@router.get("/books", response_model=list[BookOut])
def search_books(title: str, page: int = 1, page_size: int = 10, session=Depends(get_db)):
    return book_service.find_books(session, title, page, page_size)

@router.get("/books/ranking", response_model=list[RankingOut])
def revenue_ranking(session=Depends(get_db)):
    return book_service.revenue_ranking(session)

@router.get("/categories/{category_id}/books", response_model=list[BookOut])
def category_books(category_id: int, max_price: Decimal | None = None, page: int = 1, page_size: int = 10,
                   session=Depends(get_db)):
    return book_service.find_category_books(session, category_id, max_price, page, page_size)
