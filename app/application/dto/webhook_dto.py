"""
Webhook DTOs - Data Transfer Objects for webhook operations.

These Pydantic models handle serialization/deserialization and validation
for the API layer while keeping the domain layer clean.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class WebhookReceiveRequest(BaseModel):
    """Request model for receiving a webhook."""
    
    event_type: str = Field(..., description="Type of the webhook event")
    data: dict[str, Any] = Field(default_factory=dict, description="Event payload data")

    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "payment.completed",
                "data": {"order_id": "12345", "amount": 99.99}
            }
        }


class WebhookReceiveResponse(BaseModel):
    """Response model after receiving a webhook."""
    
    id: UUID = Field(..., description="Unique identifier of the webhook event")
    status: str = Field(..., description="Current status of the event")
    message: str = Field(..., description="Human-readable status message")
    idempotency_key: str = Field(..., description="Idempotency key for deduplication")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "status": "received",
                "message": "Webhook received successfully",
                "idempotency_key": "abc123def456"
            }
        }


class WebhookStatusResponse(BaseModel):
    """Response model for webhook status queries."""
    
    id: UUID = Field(..., description="Unique identifier of the webhook event")
    provider: str = Field(..., description="Webhook provider name")
    event_type: str = Field(..., description="Type of the webhook event")
    status: str = Field(..., description="Current processing status")
    created_at: datetime = Field(..., description="When the webhook was received")
    processed_at: Optional[datetime] = Field(None, description="When processing completed")
    retry_count: int = Field(..., description="Number of retry attempts")
    error_message: Optional[str] = Field(None, description="Error message if failed")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "provider": "stripe",
                "event_type": "payment.completed",
                "status": "processed",
                "created_at": "2024-01-15T10:30:00Z",
                "processed_at": "2024-01-15T10:30:05Z",
                "retry_count": 0,
                "error_message": None
            }
        }


class WebhookErrorResponse(BaseModel):
    """Response model for error responses."""
    
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error description")
    correlation_id: Optional[str] = Field(None, description="Request correlation ID")

    class Config:
        json_schema_extra = {
            "example": {
                "error": "validation_error",
                "message": "Invalid webhook signature",
                "correlation_id": "req-123456"
            }
        }


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""
    
    status: str = Field(..., description="Service health status")
    version: str = Field(..., description="Application version")
    timestamp: datetime = Field(..., description="Current server time")
    database: str = Field(..., description="Database connection status")

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "timestamp": "2024-01-15T10:30:00Z",
                "database": "connected"
            }
        }
