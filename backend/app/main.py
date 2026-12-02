import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.routes import chat
from app.utils.errors import AppError

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("my-ai")

settings = get_settings()
app = FastAPI(title="My AI Assistant", version="0.1.0")

# Allow browser requests from the URLs listed in FRONTEND_URL.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return _error(exc.status_code, exc.code, exc.message)


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, __: RequestValidationError) -> JSONResponse:
    return _error(422, "invalid_request", "The request was not valid. Check the message and try again.")


@app.exception_handler(Exception)
async def unexpected_handler(_: Request, exc: Exception) -> JSONResponse:
    log.exception("Unhandled error")  # details go to the server log only
    return _error(500, "server_error", "Something went wrong on the server.")


app.include_router(chat.router)
