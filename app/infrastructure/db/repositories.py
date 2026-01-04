"""
SQLAlchemy Webhook Repository - Implementation of WebhookRepository interface.

Provides the concrete database implementation for webhook persistence
using SQLAlchemy async operations.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.webhook_event import WebhookEvent, WebhookEventStatus
from app.domain.repositories.webhook_repository import WebhookRepository
from app.infrastructure.db.models import WebhookEventModel


class SQLAlchemyWebhookRepository(WebhookRepository):
    """
    SQLAlchemy implementation of the WebhookRepository interface.
    
    Uses async SQLAlchemy operations for all database interactions.
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize the repository.
        
        Args:
            session: SQLAlchemy async session.
        """
        self.session = session

    async def save(self, event: WebhookEvent) -> WebhookEvent:
        """Persist a webhook event."""
        model = WebhookEventModel.from_entity(event)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return model.to_entity()

    async def get_by_id(self, event_id: UUID) -> Optional[WebhookEvent]:
        """Retrieve a webhook event by its ID."""
        stmt = select(WebhookEventModel).where(
            WebhookEventModel.id == str(event_id)
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return model.to_entity() if model else None

    async def exists_by_idempotency_key(self, idempotency_key: str) -> bool:
        """Check if a webhook event with the given idempotency key exists."""
        stmt = select(WebhookEventModel.id).where(
            WebhookEventModel.idempotency_key == idempotency_key
        ).limit(1)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def get_by_idempotency_key(self, idempotency_key: str) -> Optional[WebhookEvent]:
        """Retrieve a webhook event by its idempotency key."""
        stmt = select(WebhookEventModel).where(
            WebhookEventModel.idempotency_key == idempotency_key
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return model.to_entity() if model else None

    async def update_status(
        self,
        event_id: UUID,
        status: WebhookEventStatus,
        error_message: Optional[str] = None
    ) -> Optional[WebhookEvent]:
        """Update the status of a webhook event."""
        stmt = select(WebhookEventModel).where(
            WebhookEventModel.id == str(event_id)
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        
        if not model:
            return None
        
        model.status = status.value
        if error_message is not None:
            model.error_message = error_message
        if status in (WebhookEventStatus.PROCESSED, WebhookEventStatus.FAILED):
            model.processed_at = datetime.utcnow()
        
        await self.session.flush()
        await self.session.refresh(model)
        return model.to_entity()

    async def get_pending_events(self, limit: int = 100) -> list[WebhookEvent]:
        """Retrieve webhook events that are pending processing."""
        stmt = (
            select(WebhookEventModel)
            .where(WebhookEventModel.status == WebhookEventStatus.RECEIVED.value)
            .order_by(WebhookEventModel.created_at)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        models = result.scalars().all()
        return [model.to_entity() for model in models]

    async def get_failed_events(
        self, 
        max_retries: int = 3, 
        limit: int = 100
    ) -> list[WebhookEvent]:
        """Retrieve failed webhook events eligible for retry."""
        stmt = (
            select(WebhookEventModel)
            .where(
                and_(
                    WebhookEventModel.status == WebhookEventStatus.FAILED.value,
                    WebhookEventModel.retry_count < max_retries
                )
            )
            .order_by(WebhookEventModel.created_at)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        models = result.scalars().all()
        return [model.to_entity() for model in models]
