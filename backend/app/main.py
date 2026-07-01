from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.graph_ai_routes import router as graph_ai_router
from .api.graph_routes import router as graph_router
from .api.import_routes import router as import_router
from .api.telegram_routes import router as telegram_router
from .core.neo4j import close_driver


# Runs application startup and shutdown hooks for shared resources.
@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    close_driver()


# Creates the FastAPI app, middleware, exception handlers, and route bindings.
def create_app() -> FastAPI:
    app = FastAPI(title="System Dependency API", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Reports whether the API process is responding.
    @app.get("/health")
    def health_check():
        return {"ok": True}

    # Converts FastAPI HTTP errors into the frontend error envelope.
    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request, exc: HTTPException):
        detail = exc.detail if isinstance(exc.detail, str) else "Request failed."
        return JSONResponse(status_code=exc.status_code, content={"error": detail})

    # Converts unexpected exceptions into the frontend error envelope.
    @app.exception_handler(Exception)
    async def generic_exception_handler(_request, exc: Exception):
        return JSONResponse(status_code=500, content={"error": str(exc) or "Server error."})

    app.include_router(graph_router)
    app.include_router(graph_ai_router)
    app.include_router(import_router)
    app.include_router(telegram_router)
    return app


app = create_app()
