"""
Main FastAPI application for Spectra backend.
"""

from datetime import datetime, timezone

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.users import router as users_router
from app.core.config import get_settings
from app.core.database import init_db

# Database connection will be handled by SQLAlchemy engine

# Initialize settings
settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title="Spectra API",
    description="Lumina Backend - Financial Analysis & Portfolio Management",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Aurora frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(users_router, prefix=settings.api_v1_prefix)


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
            "assets": "not_implemented",
            "transactions": "not_implemented",
            "portfolio": "not_implemented",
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
