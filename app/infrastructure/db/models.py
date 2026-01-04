"""
Database Models - SQLAlchemy ORM models for webhook events.

Maps domain entities to database tables. These models are used
only in the infrastructure layer and don't leak into the domain.
"""

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, DateTime, Enum, String, Text, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.entities.webhook_event import WebhookEvent, WebhookEventStatus
from app.infrastructure.db.session import Base


class WebhookEventModel(Base):
    """
    SQLAlchemy model for webhook events.
    
    Maps to the 'webhook_events' table in the database.
    """
    
    __tablename__ = "webhook_events"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), 
        primary_key=True, 
        default=lambda: str(uuid4())
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    signature: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), 
        nullable=False, 
        default=WebhookEventStatus.RECEIVED.value,
        index=True
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(64), 
        nullable=False, 
        unique=True, 
        index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, 
        nullable=False, 
        default=datetime.utcnow
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    correlation_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    def to_entity(self) -> WebhookEvent:
        """
        Convert ORM model to domain entity.
        
        Returns:
            WebhookEvent domain entity.
        """
        from uuid import UUID as UUIDType
        return WebhookEvent(
            id=UUIDType(self.id),
            provider=self.provider,
            event_type=self.event_type,
            payload=self.payload,
            signature=self.signature,
            status=WebhookEventStatus(self.status),
            idempotency_key=self.idempotency_key,
            created_at=self.created_at,
            processed_at=self.processed_at,
            retry_count=self.retry_count,
            error_message=self.error_message,
            correlation_id=self.correlation_id,
        )

    @classmethod
    def from_entity(cls, entity: WebhookEvent) -> "WebhookEventModel":
        """
        Create ORM model from domain entity.
        
        Args:
            entity: WebhookEvent domain entity.
            
        Returns:
            WebhookEventModel ORM instance.
        """
        return cls(
            id=str(entity.id),
            provider=entity.provider,
            event_type=entity.event_type,
            payload=entity.payload,
            signature=entity.signature,
            status=entity.status.value,
            idempotency_key=entity.idempotency_key,
            created_at=entity.created_at,
            processed_at=entity.processed_at,
            retry_count=entity.retry_count,
            error_message=entity.error_message,
            correlation_id=entity.correlation_id,
        )
