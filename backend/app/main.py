"""FastAPI application factory and shared exception handling."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.graph_ai_routes import router as graph_ai_router
from .api.graph_routes import router as graph_router
from .api.import_routes import router as import_router
from .api.evidence_routes import router as evidence_router
from .api.knowledge_routes import router as knowledge_router
from .api.telegram_routes import router as telegram_router
from .core.neo4j import close_driver


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Run application startup and shutdown hooks for shared resources."""

    yield
    close_driver()


def create_app() -> FastAPI:
    """Create the FastAPI app, middleware, exception handlers, and route bindings."""

    app = FastAPI(title="System Dependency API", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health_check():
        """Report whether the API process is responding."""

        return {"ok": True}

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request, exc: HTTPException):
        """Convert FastAPI HTTP errors into the frontend error envelope."""

        detail = exc.detail if isinstance(exc.detail, str) else "Request failed."
        return JSONResponse(status_code=exc.status_code, content={"error": detail})

    @app.exception_handler(Exception)
    async def generic_exception_handler(_request, exc: Exception):
        """Convert unexpected exceptions into the frontend error envelope."""

        return JSONResponse(status_code=500, content={"error": str(exc) or "Server error."})

    app.include_router(graph_router)
    app.include_router(graph_ai_router)
    app.include_router(import_router)
    app.include_router(evidence_router)
    app.include_router(knowledge_router)
    app.include_router(telegram_router)
    return app


app = create_app()
