import secrets
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from config import settings

SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}
EXEMPT_PATHS = {
    "/api/auth/login",
    "/api/auth/register",
    "/docs",
    "/redoc",
    "/openapi.json"
}

class CSRFMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        csrf_cookie = request.cookies.get("csrf_token")
        token_to_set = None

        # Generate a new CSRF token if one doesn't exist
        if not csrf_cookie:
            csrf_cookie = secrets.token_hex(32)
            token_to_set = csrf_cookie

        # Validate CSRF token for mutating requests
        if request.method not in SAFE_METHODS and request.url.path not in EXEMPT_PATHS:
            csrf_header = request.headers.get("X-CSRF-Token")
            
            if not csrf_header or not secrets.compare_digest(csrf_cookie, csrf_header):
                return JSONResponse(
                    status_code=403,
                    content={"detail": "CSRF token missing or incorrect."}
                )

        response = await call_next(request)

        # Attach the CSRF cookie if it was newly generated
        if token_to_set:
            is_production = settings.ENVIRONMENT == "production"
            response.set_cookie(
                key="csrf_token",
                value=token_to_set,
                httponly=False,  # Frontend JavaScript needs to read this
                samesite="lax",
                secure=is_production,
            )

        return response
