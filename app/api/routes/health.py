"""
Health Check Routes - Application health and status endpoints.

Provides endpoints for monitoring application health and
database connectivity.
"""

from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session
from app.application.dto.webhook_dto import HealthResponse
from app.core.config import get_settings


router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health Check",
    description="Check the health status of the application and its dependencies."
)
async def health_check(
    session: AsyncSession = Depends(get_db_session)
) -> HealthResponse:
    """
    Perform health check on the application.
    
    Checks:
    - Application is running
    - Database is connected
    
    Returns:
        HealthResponse with status information.
    """
    settings = get_settings()
    
    # Check database connection
    db_status = "connected"
    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        db_status = "disconnected"
    
    return HealthResponse(
        status="healthy" if db_status == "connected" else "degraded",
        version=settings.app_version,
        timestamp=datetime.utcnow(),
        database=db_status
    )


@router.get(
    "/",
    summary="Root",
    description="Root endpoint with basic service information."
)
async def root() -> dict:
    """
    Root endpoint.
    
    Returns:
        Basic service information.
    """
    settings = get_settings()
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs"
    }
