"""
Middleware for AgentWorld API Gateway
"""

import time
import uuid
from typing import Callable
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.datastructures import Headers
import structlog

logger = structlog.get_logger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware using Redis"""
    
    def __init__(self, app, redis_client=None, requests: int = 100, window: int = 60):
        super().__init__(app)
        self.redis = redis_client
        self.requests = requests
        self.window = window
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for health checks
        if request.url.path == "/health":
            return await call_next(request)
        
        # Get client identifier
        client_id = request.client.host if request.client else "unknown"
        
        # In production, check Redis for rate limit
        # For now, allow all requests
        # key = f"ratelimit:{client_id}:{int(time.time() / self.window)}"
        
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(self.requests)
        response.headers["X-RateLimit-Remaining"] = str(self.requests - 1)
        
        return response


class IdempotencyMiddleware(BaseHTTPMiddleware):
    """Idempotency key validation for POST requests"""
    
    def __init__(self, app, redis_client=None):
        super().__init__(app)
        self.redis = redis_client
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Only apply to mutating methods
        if request.method not in ("POST", "PUT", "PATCH"):
            return await call_next(request)
        
        # Extract idempotency key
        idempotency_key = request.headers.get("Idempotency-Key")
        
        if idempotency_key:
            # Check if already processed
            # In production, check Redis
            pass
        
        response = await call_next(request)
        
        # Add idempotency key to response headers
        if idempotency_key:
            response.headers["Idempotency-Key"] = idempotency_key
        
        return response


class AuditMiddleware(BaseHTTPMiddleware):
    """Audit logging for consequential actions"""
    
    def __init__(self, app):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = str(uuid.uuid4())
        start_time = time.time()
        
        # Add request ID to state
        request.state.request_id = request_id
        
        # Log request
        logger.info(
            "request_started",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            client=request.client.host if request.client else None,
        )
        
        response = await call_next(request)
        
        # Log response
        duration = time.time() - start_time
        logger.info(
            "request_completed",
            request_id=request_id,
            status_code=response.status_code,
            duration_ms=int(duration * 1000),
        )
        
        # Add request ID to response
        response.headers["X-Request-ID"] = request_id
        
        return response
