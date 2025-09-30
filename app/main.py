"""
Main FastAPI application for Spectra backend.
"""

from datetime import datetime, timezone

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from app.admin import create_admin
from app.api.assets import router as assets_router
from app.api.auth import router as auth_router
from app.api.portfolio import router as portfolio_router
from app.api.transactions import router as transactions_router
from app.api.users import router as users_router
from app.core.config import get_settings
from app.core.database import engine, init_db
from app.core.security import rate_limit_middleware, security_headers_middleware

settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title="Spectra API",
    description="Lumina Backend - Financial Analysis & Portfolio Management",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add security middleware
app.middleware("http")(security_headers_middleware)
app.middleware("http")(rate_limit_middleware)

# Add session middleware for SQLAdmin authentication
app.add_middleware(SessionMiddleware, secret_key="your-secret-key-here")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # Aurora frontend
        "http://localhost:8080",  # Alternative frontend port
        "http://localhost:3001",  # Alternative frontend port
        "http://127.0.0.1:3000",  # IPv4 localhost
        "http://127.0.0.1:8080",  # IPv4 localhost alternative
        "http://localhost:5173",  # Vite dev server default
        "http://127.0.0.1:5173",  # Vite dev server IPv4
    ]
    + (["*"] if settings.environment == "development" and settings.debug else []),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=[
        "Accept",
        "Accept-Language",
        "Content-Language",
        "Content-Type",
        "Authorization",
        "X-Requested-With",
        "Origin",
        "Cache-Control",
    ],
)

# Include API routers
app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(users_router, prefix=settings.api_v1_prefix)
app.include_router(assets_router, prefix=settings.api_v1_prefix)
app.include_router(transactions_router, prefix=settings.api_v1_prefix)
app.include_router(portfolio_router, prefix=settings.api_v1_prefix)

# Create and configure SQLAdmin
admin = create_admin(app, engine)


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    try:
        await init_db()
        print("✅ Database initialized successfully")
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        raise


async def check_database_connection():
    """Check database connection health."""
    try:
        from sqlalchemy import text

        from app.core.database import engine

        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        return "connected"
    except Exception as e:
        return f"error: {str(e)[:50]}..."


@app.get("/")
async def root():
    """Root endpoint with basic API information."""
    return {
        "message": "Spectra API - Lumina Backend",
        "version": "0.1.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "online",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring and load balancers."""
    db_status = await check_database_connection()

    return {
        "status": "healthy",
        "service": "spectra",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": settings.app_version,
        "environment": settings.environment,
        "database": db_status,
        "database_url_type": "postgresql" if settings.database_url else "sqlite",
    }


@app.get("/api/v1/status")
async def api_status():
    """API status endpoint with detailed information."""
    return {
        "api_version": "v1",
        "service": "spectra",
        "status": "operational",
        "features": {
            "assets": "implemented",
            "transactions": "implemented",
            "portfolio": "implemented",
            "analysis": "not_implemented",
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
