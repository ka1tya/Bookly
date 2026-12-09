from fastapi import FastAPI
from fastapi.responses import JSONResponse
from src.services.errors import ConflictError, NotFoundError, ValidationError

app = FastAPI(title="Bookly", description="HTTP API інтернет-магазину книг")

@app.exception_handler(ValidationError)
def validation_error(request, error):
    return JSONResponse(status_code=400, content={"detail": str(error)})

@app.exception_handler(NotFoundError)
def not_found_error(request, error):
    return JSONResponse(status_code=404, content={"detail": str(error)})

@app.exception_handler(ConflictError)
def conflict_error(request, error):
    return JSONResponse(status_code=409, content={"detail": str(error)})