"""FastAPI application factory for AeroOps Phase 6."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from aeroops_api.config import APISettings
from aeroops_api.executor import BoundedJobExecutor
from aeroops_api.models.database import Base, build_engine, build_session_factory
from aeroops_api.routes import experiments, health, results, scenarios, simulations
from aeroops_api.schemas.responses import ErrorResponse


def create_app(settings: APISettings | None = None, *, init_schema: bool = True) -> FastAPI:
    cfg = settings if settings is not None else APISettings()
    engine = build_engine(cfg.database_url)
    if init_schema:
        Base.metadata.create_all(bind=engine)
    session_factory = build_session_factory(engine)
    executor = BoundedJobExecutor(
        max_workers=cfg.max_workers,
        max_pending_jobs=cfg.max_pending_jobs,
    )

    @asynccontextmanager
    async def lifespan(app_instance: FastAPI) -> AsyncIterator[None]:
        app_instance.state.settings = cfg
        app_instance.state.engine = engine
        app_instance.state.session_factory = session_factory
        app_instance.state.executor = executor
        yield
        executor.shutdown(wait=True)
        engine.dispose()

    app = FastAPI(
        title=cfg.app_name,
        version=cfg.api_version,
        description=(
            "Versioned REST API wrapping the AeroOps headless discrete-event simulation "
            "and CRN experiment engine. All outputs are experimental simulation artifacts, "
            "not real-world ATC or surveillance data."
        ),
        lifespan=lifespan,
    )
    app.state.settings = cfg
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.executor = executor

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        del request
        body = ErrorResponse(
            error="HTTP_ERROR",
            detail=str(exc.detail),
            status_code=exc.status_code,
        )
        return JSONResponse(status_code=exc.status_code, content=body.model_dump())

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        del request, exc
        body = ErrorResponse(
            error="INTERNAL_SERVER_ERROR",
            detail="An unexpected server error occurred.",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=body.model_dump(),
        )

    prefix = "/api/v1"
    app.include_router(health.router, prefix=prefix)
    app.include_router(scenarios.router, prefix=prefix)
    app.include_router(simulations.router, prefix=prefix)
    app.include_router(experiments.router, prefix=prefix)
    app.include_router(results.router, prefix=prefix)
    return app


app = create_app()
