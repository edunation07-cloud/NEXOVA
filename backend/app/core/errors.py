import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logging.getLogger("nexova.api").exception("Unhandled request error at %s", request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})
