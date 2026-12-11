from fastapi import FastAPI
from fastapi.responses import JSONResponse
from src.controllers import book_controller, customer_controller, order_controller, payment_controller
from src.services.errors import ConflictError, NotFoundError, ValidationError

app = FastAPI(title="Bookly", description="HTTP API інтернет-магазину книг")
app.include_router(customer_controller.router)
app.include_router(order_controller.router)
app.include_router(payment_controller.router)
app.include_router(book_controller.router)

@app.exception_handler(ValidationError)
def validation_error(request, error):
    return JSONResponse(status_code=400, content={"detail": str(error)})

@app.exception_handler(NotFoundError)
def not_found_error(request, error):
    return JSONResponse(status_code=404, content={"detail": str(error)})

@app.exception_handler(ConflictError)
def conflict_error(request, error):
    return JSONResponse(status_code=409, content={"detail": str(error)})