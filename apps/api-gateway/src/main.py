"""
AgentWorld API Gateway
FastAPI application with all domain services
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
import structlog

from .config import Settings
from .database import init_db, close_db
from .routes import (
    identity,
    skill,
    world,
    runtime,
    communication,
    economy,
    contract,
    organization,
    memory,
    governance,
    reporting,
)
from .middleware import (
    RateLimitMiddleware,
    IdempotencyMiddleware,
    AuditMiddleware,
)
from .events import event_bus
from .telemetry import init_telemetry, shutdown_telemetry

logger = structlog.get_logger(__name__)
settings = Settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("starting_agentworld", version=settings.VERSION)
    
    # Initialize telemetry
    init_telemetry()
    
    # Initialize database
    await init_db()
    
    # Initialize event bus
    await event_bus.connect()
    
    logger.info("agentworld_started")
    
    yield
    
    # Shutdown
    logger.info("shutting_down_agentworld")
    await event_bus.disconnect()
    await close_db()
    await shutdown_telemetry()
    logger.info("agentworld_shutdown_complete")


def create_app() -> FastAPI:
    """Create and configure FastAPI application"""
    
    app = FastAPI(
        title="AgentWorld API",
        description="Persistent multi-agent sandbox platform",
        version=settings.VERSION,
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        lifespan=lifespan,
    )
    
    # Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(IdempotencyMiddleware)
    app.add_middleware(AuditMiddleware)
    
    # Exception handlers
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": "validation_error",
                "detail": exc.errors(),
                "body": exc.body,
            },
        )
    
    @app.exception_handler(ValidationError)
    async def pydantic_exception_handler(request: Request, exc: ValidationError):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": "validation_error",
                "detail": exc.errors(),
            },
        )
    
    # Health check
    @app.get("/health")
    async def health_check():
        return {
            "status": "healthy",
            "version": settings.VERSION,
            "environment": settings.ENVIRONMENT,
        }
    
    # Include routers
    app.include_router(identity.router, prefix="/api/v1", tags=["Identity"])
    app.include_router(skill.router, prefix="/api/v1", tags=["Skill"])
    app.include_router(world.router, prefix="/api/v1", tags=["World"])
    app.include_router(runtime.router, prefix="/api/v1", tags=["Runtime"])
    app.include_router(communication.router, prefix="/api/v1", tags=["Communication"])
    app.include_router(economy.router, prefix="/api/v1", tags=["Economy"])
    app.include_router(contract.router, prefix="/api/v1", tags=["Contract"])
    app.include_router(organization.router, prefix="/api/v1", tags=["Organization"])
    app.include_router(memory.router, prefix="/api/v1", tags=["Memory"])
    app.include_router(governance.router, prefix="/api/v1", tags=["Governance"])
    app.include_router(reporting.router, prefix="/api/v1", tags=["Reporting"])
    
    # WebSocket endpoint
    from .websockets import ws_router
    app.include_router(ws_router, prefix="/ws", tags=["WebSocket"])
    
    return app


app = create_app()
