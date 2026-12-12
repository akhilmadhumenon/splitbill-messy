from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class NotFound(Exception):
    """The group does not exist."""


def install_handlers(application: FastAPI) -> None:
    @application.exception_handler(NotFound)
    def missing(request: Request, exc: NotFound):
        return JSONResponse(status_code=404, content={"detail": "group not found"})

    @application.exception_handler(ValueError)
    def refused(request: Request, exc: ValueError):
        return JSONResponse(status_code=400, content={"detail": f"invalid {exc}"})
