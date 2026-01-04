"""
WebhookRepository Interface - Abstract repository for webhook persistence.

This interface defines the contract for webhook event storage without
specifying any implementation details.
"""

from abc import ABC, abstractmethod
from typing import Optional
from uuid import UUID

from app.domain.entities.webhook_event import WebhookEvent, WebhookEventStatus


class WebhookRepository(ABC):
    """
    Abstract repository interface for WebhookEvent persistence.
    
    Implementations of this interface handle the actual storage mechanism
    (database, in-memory, etc.) while the domain layer remains decoupled
    from infrastructure concerns.
    """

    @abstractmethod
    async def save(self, event: WebhookEvent) -> WebhookEvent:
        """
        Persist a webhook event.
        
        Args:
            event: The webhook event to save.
            
        Returns:
            The saved webhook event with any generated fields populated.
        """
        pass

    @abstractmethod
    async def get_by_id(self, event_id: UUID) -> Optional[WebhookEvent]:
        """
        Retrieve a webhook event by its ID.
        
        Args:
            event_id: The unique identifier of the event.
            
        Returns:
            The webhook event if found, None otherwise.
        """
        pass

    @abstractmethod
    async def exists_by_idempotency_key(self, idempotency_key: str) -> bool:
        """
        Check if a webhook event with the given idempotency key exists.
        
        Args:
            idempotency_key: The idempotency key to check.
            
        Returns:
            True if an event with this key exists, False otherwise.
        """
        pass

    @abstractmethod
    async def get_by_idempotency_key(self, idempotency_key: str) -> Optional[WebhookEvent]:
        """
        Retrieve a webhook event by its idempotency key.
        
        Args:
            idempotency_key: The idempotency key to search for.
            
        Returns:
            The webhook event if found, None otherwise.
        """
        pass

    @abstractmethod
    async def update_status(
        self, 
        event_id: UUID, 
        status: WebhookEventStatus,
        error_message: Optional[str] = None
    ) -> Optional[WebhookEvent]:
        """
        Update the status of a webhook event.
        
        Args:
            event_id: The unique identifier of the event.
            status: The new status to set.
            error_message: Optional error message (for FAILED status).
            
        Returns:
            The updated webhook event if found, None otherwise.
        """
        pass

    @abstractmethod
    async def get_pending_events(self, limit: int = 100) -> list[WebhookEvent]:
        """
        Retrieve webhook events that are pending processing.
        
        Args:
            limit: Maximum number of events to retrieve.
            
        Returns:
            List of webhook events with RECEIVED status.
        """
        pass

    @abstractmethod
    async def get_failed_events(self, max_retries: int = 3, limit: int = 100) -> list[WebhookEvent]:
        """
        Retrieve failed webhook events eligible for retry.
        
        Args:
            max_retries: Maximum retry count threshold.
            limit: Maximum number of events to retrieve.
            
        Returns:
            List of failed webhook events that haven't exceeded retry limit.
        """
        pass
