"""FastAPI application."""
from __future__ import annotations

import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from app.agent import graph as agent_graph
from app.api.v1.routes import router
from app.core.config import get_settings
from app.core.db import session_factory
from app.core.errors import install_error_handlers, problem_response
from app.core.logging import configure_logging
from app.services import draft_store

log = logging.getLogger("app.main")


class RequestContext(BaseHTTPMiddleware):
    """Request IDs and security headers on every response."""

    async def dispatch(self, request: Request, call_next):
        request.state.request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response


def _clear_abandoned_runs() -> None:
    db = session_factory()()
    try:
        cleared = draft_store.clear_abandoned_runs(db)
        db.commit()
        if cleared:
            log.warning("cleared_abandoned_runs", extra={"count": cleared})
    except Exception:  # a database problem at startup shows up on the first request, with a clearer error
        log.exception("clear_abandoned_runs_failed")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    _clear_abandoned_runs()
    yield
    agent_graph.shutdown()


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(title="RCA Copilot", version="2.0.0", lifespan=lifespan,
                  docs_url="/docs" if s.app_env.lower() in ("dev", "test", "local") else None)
    install_error_handlers(app)
    app.add_middleware(RequestContext)
    app.add_middleware(CORSMiddleware, allow_origins=s.cors_origin_list, allow_methods=["*"], allow_headers=["*"],
                       expose_headers=["X-Request-ID", "X-Run-Id"])
    app.include_router(router)

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception):
        log.exception("unhandled_error")
        return problem_response(request, 500, "INTERNAL_ERROR", "Something went wrong", "The record is unchanged. Please retry.")

    return app


app = create_app()
