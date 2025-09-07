"""
Security utilities and middleware for enhanced JWT authentication.
"""

import logging
import time
from collections import defaultdict, deque
from typing import Dict, Optional

from fastapi import HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

logger = logging.getLogger(__name__)


class RateLimiter:
    """Simple in-memory rate limiter for API endpoints."""

    def __init__(self, max_requests: int = 100, time_window: int = 60):
        """
        Initialize rate limiter.

        Args:
            max_requests: Maximum requests per time window
            time_window: Time window in seconds
        """
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests: Dict[str, deque] = defaultdict(deque)

    def is_allowed(self, client_id: str) -> bool:
        """
        Check if request is allowed for the client.

        Args:
            client_id: Client identifier (IP address or user ID)

        Returns:
            bool: True if request is allowed, False otherwise
        """
        now = time.time()
        client_requests = self.requests[client_id]

        # Remove old requests outside the time window
        while client_requests and client_requests[0] <= now - self.time_window:
            client_requests.popleft()

        # Check if under the limit
        if len(client_requests) >= self.max_requests:
            return False

        # Add current request
        client_requests.append(now)
        return True

    def get_remaining_requests(self, client_id: str) -> int:
        """
        Get remaining requests for the client.

        Args:
            client_id: Client identifier

        Returns:
            int: Number of remaining requests
        """
        now = time.time()
        client_requests = self.requests[client_id]

        # Remove old requests
        while client_requests and client_requests[0] <= now - self.time_window:
            client_requests.popleft()

        return max(0, self.max_requests - len(client_requests))


# Global rate limiters for different endpoints
auth_rate_limiter = RateLimiter(max_requests=5, time_window=300)  # 5 requests per 5 minutes for auth
api_rate_limiter = RateLimiter(max_requests=100, time_window=60)  # 100 requests per minute for API


def get_client_ip(request: Request) -> str:
    """
    Get client IP address from request.

    Args:
        request: FastAPI request object

    Returns:
        str: Client IP address
    """
    # Check for forwarded headers first (for reverse proxies)
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return str(forwarded_for.split(",")[0].strip())

    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return str(real_ip)

    # Fallback to direct client IP
    return request.client.host if request.client else "unknown"


async def rate_limit_middleware(request: Request, call_next):
    """
    Rate limiting middleware for FastAPI.

    Args:
        request: FastAPI request object
        call_next: Next middleware/handler

    Returns:
        Response: HTTP response
    """
    client_ip = get_client_ip(request)
    path = request.url.path

    # Apply different rate limits based on endpoint
    if path.startswith("/api/v1/auth/"):
        if not auth_rate_limiter.is_allowed(client_ip):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many authentication attempts. Please try again later.",
                headers={
                    "Retry-After": "300",  # 5 minutes
                    "X-RateLimit-Limit": str(auth_rate_limiter.max_requests),
                    "X-RateLimit-Remaining": str(auth_rate_limiter.get_remaining_requests(client_ip)),
                    "X-RateLimit-Reset": str(int(time.time()) + auth_rate_limiter.time_window),
                },
            )
    elif path.startswith("/api/v1/"):
        if not api_rate_limiter.is_allowed(client_ip):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many API requests. Please try again later.",
                headers={
                    "Retry-After": "60",  # 1 minute
                    "X-RateLimit-Limit": str(api_rate_limiter.max_requests),
                    "X-RateLimit-Remaining": str(api_rate_limiter.get_remaining_requests(client_ip)),
                    "X-RateLimit-Reset": str(int(time.time()) + api_rate_limiter.time_window),
                },
            )

    response = await call_next(request)
    return response


class SecureHTTPBearer(HTTPBearer):
    """Enhanced HTTP Bearer with additional security checks."""

    def __init__(self, auto_error: bool = True):
        super().__init__(auto_error=auto_error)

    async def __call__(self, request: Request) -> Optional[HTTPAuthorizationCredentials]:
        """
        Extract and validate Bearer token with security checks.

        Args:
            request: FastAPI request object

        Returns:
            HTTPAuthorizationCredentials: Valid credentials or None
        """
        credentials = await super().__call__(request)

        if not credentials:
            return None

        # Additional security checks
        token = credentials.credentials

        # Check token length (basic validation)
        if len(token) < 10:
            logger.warning(f"Token too short from IP: {get_client_ip(request)}")
            if self.auto_error:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token format",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            return None

        # Check for suspicious patterns
        if token.count(".") != 2:  # JWT should have exactly 2 dots
            logger.warning(f"Invalid JWT format from IP: {get_client_ip(request)}")
            if self.auto_error:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token format",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            return None

        return credentials


# Enhanced security scheme
secure_http_bearer = SecureHTTPBearer(auto_error=False)


def validate_token_strength(token: str) -> bool:
    """
    Validate JWT token strength and format.

    Args:
        token: JWT token string

    Returns:
        bool: True if token appears valid, False otherwise
    """
    if not token:
        return False

    # Basic format validation
    parts = token.split(".")
    if len(parts) != 3:
        return False

    # Check if parts are base64 encoded (basic check)
    try:
        import base64

        for part in parts:
            # Add padding if needed
            missing_padding = len(part) % 4
            if missing_padding:
                part += "=" * (4 - missing_padding)
            base64.urlsafe_b64decode(part)
    except Exception:
        return False

    return True


def log_security_event(event_type: str, details: str, request: Optional[Request] = None):
    """
    Log security-related events.

    Args:
        event_type: Type of security event
        details: Event details
        request: Optional request object for context
    """
    client_ip = get_client_ip(request) if request else "unknown"
    logger.warning(f"Security Event - {event_type}: {details} from IP: {client_ip}")


# Security headers middleware
async def security_headers_middleware(request: Request, call_next):
    """
    Add security headers to responses.

    Args:
        request: FastAPI request object
        call_next: Next middleware/handler

    Returns:
        Response: HTTP response with security headers
    """
    response = await call_next(request)

    # Add security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

    # Only add HSTS in production
    if request.url.scheme == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    return response
