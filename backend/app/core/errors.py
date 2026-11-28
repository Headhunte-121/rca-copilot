"""RFC 7807 problem+json errors."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class ProblemError(Exception):
    def __init__(self, status: int, code: str, title: str, detail: str = "", extra: Optional[Dict[str, Any]] = None):
        self.status, self.code, self.title, self.detail = status, code, title, detail or title
        self.extra = extra or {}
        super().__init__(f"{code}: {self.detail}")


class GateFailure(ProblemError):
    def __init__(self, gate_failures: List[Dict[str, Any]], detail: str = "Commit gates not satisfied"):
        super().__init__(422, "GATES_FAILED", "Commit rejected", detail, {"gate_failures": gate_failures})


def problem_response(request: Request, status: int, code: str, title: str, detail: str, extra: Optional[dict] = None):
    body = {"type": f"https://rca-copilot.local/problems/{code.lower()}", "title": title, "status": status,
            "detail": detail, "code": code, "instance": str(request.url.path)}
    rid = getattr(request.state, "request_id", None)
    if rid:
        body["request_id"] = rid
    if extra:
        body.update(extra)
    return JSONResponse(body, status_code=status, media_type="application/problem+json")


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemError)
    async def _problem(request: Request, exc: ProblemError):
        return problem_response(request, exc.status, exc.code, exc.title, exc.detail, exc.extra)

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException):
        return problem_response(request, exc.status_code, f"HTTP_{exc.status_code}", str(exc.detail), str(exc.detail))

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError):
        errs = [{"loc": [str(x) for x in e.get("loc", [])], "msg": e.get("msg")} for e in exc.errors()]
        return problem_response(request, 422, "VALIDATION_ERROR", "Invalid request", "Request validation failed", {"errors": errs})
