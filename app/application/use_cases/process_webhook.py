"""
ProcessWebhookUseCase - Handles webhook processing logic.

This use case executes the actual business logic for processing
a webhook event, including error handling and status updates.
"""

import structlog
from typing import Any, Callable, Optional
from uuid import UUID

from app.domain.entities.webhook_event import WebhookEvent, WebhookEventStatus
from app.domain.repositories.webhook_repository import WebhookRepository


logger = structlog.get_logger(__name__)


# Type alias for webhook handlers
WebhookHandler = Callable[[WebhookEvent], Any]


class ProcessWebhookResult:
    """Result object for the ProcessWebhookUseCase."""
    
    def __init__(
        self,
        success: bool,
        event: Optional[WebhookEvent] = None,
        message: str = "",
        should_retry: bool = False
    ):
        self.success = success
        self.event = event
        self.message = message
        self.should_retry = should_retry


class ProcessWebhookUseCase:
    """
    Use case for processing webhook events.
    
    Responsibilities:
    - Mark event as processing
    - Execute the appropriate handler for the event type
    - Handle errors and update status accordingly
    - Determine if retry is needed
    """

    def __init__(
        self,
        repository: WebhookRepository,
        handlers: Optional[dict[str, WebhookHandler]] = None,
        max_retries: int = 3
    ):
        """
        Initialize the use case.
        
        Args:
            repository: Repository for webhook persistence.
            handlers: Dictionary of event_type -> handler function.
            max_retries: Maximum number of retry attempts.
        """
        self.repository = repository
        self.handlers = handlers or {}
        self.max_retries = max_retries

    def register_handler(self, event_type: str, handler: WebhookHandler) -> None:
        """
        Register a handler for a specific event type.
        
        Args:
            event_type: The event type to handle (e.g., 'payment.completed').
            handler: The handler function to execute.
        """
        self.handlers[event_type] = handler
        logger.info("Handler registered", event_type=event_type)

    async def execute(self, event_id: UUID) -> ProcessWebhookResult:
        """
        Execute the process webhook use case.
        
        Args:
            event_id: The UUID of the webhook event to process.
            
        Returns:
            ProcessWebhookResult with success status and details.
        """
        log = logger.bind(event_id=str(event_id))
        
        # Step 1: Retrieve the event
        event = await self.repository.get_by_id(event_id)
        if not event:
            log.warning("Event not found")
            return ProcessWebhookResult(
                success=False,
                message=f"Event not found: {event_id}"
            )

        log = log.bind(
            provider=event.provider,
            event_type=event.event_type,
            correlation_id=event.correlation_id
        )

        # Step 2: Check if already processed
        if event.status == WebhookEventStatus.PROCESSED:
            log.info("Event already processed")
            return ProcessWebhookResult(
                success=True,
                event=event,
                message="Event already processed"
            )

        # Step 3: Mark as processing
        event.mark_processing()
        await self.repository.update_status(event_id, WebhookEventStatus.PROCESSING)
        log.info("Event marked as processing")

        # Step 4: Find and execute handler
        handler = self._find_handler(event)
        if not handler:
            log.warning("No handler found for event type")
            # Still mark as processed - we just don't have logic for this event type
            event.mark_processed()
            await self.repository.update_status(event_id, WebhookEventStatus.PROCESSED)
            return ProcessWebhookResult(
                success=True,
                event=event,
                message=f"No handler registered for event type: {event.event_type}"
            )

        try:
            # Execute the handler
            log.info("Executing handler")
            await self._execute_handler(handler, event)
            
            # Mark as processed
            event.mark_processed()
            await self.repository.update_status(event_id, WebhookEventStatus.PROCESSED)
            log.info("Event processed successfully")
            
            return ProcessWebhookResult(
                success=True,
                event=event,
                message="Event processed successfully"
            )
            
        except Exception as e:
            error_message = str(e)
            log.error("Handler execution failed", error=error_message)
            
            # Increment retry count
            event.increment_retry()
            
            # Determine if should retry
            should_retry = event.can_retry(self.max_retries)
            
            if should_retry:
                # Reset for retry
                event.reset_for_retry()
                await self.repository.update_status(
                    event_id, 
                    WebhookEventStatus.RECEIVED,
                    error_message=f"Retry {event.retry_count}: {error_message}"
                )
                log.info("Event scheduled for retry", retry_count=event.retry_count)
            else:
                # Mark as permanently failed
                event.mark_failed(error_message)
                await self.repository.update_status(
                    event_id,
                    WebhookEventStatus.FAILED,
                    error_message=error_message
                )
                log.warning("Event permanently failed", retry_count=event.retry_count)

            return ProcessWebhookResult(
                success=False,
                event=event,
                message=error_message,
                should_retry=should_retry
            )

    def _find_handler(self, event: WebhookEvent) -> Optional[WebhookHandler]:
        """
        Find the appropriate handler for an event.
        
        Supports both exact match and wildcard patterns.
        
        Args:
            event: The webhook event.
            
        Returns:
            The handler function if found, None otherwise.
        """
        # Try exact match first
        if event.event_type in self.handlers:
            return self.handlers[event.event_type]
        
        # Try wildcard patterns (e.g., "payment.*" matches "payment.completed")
        for pattern, handler in self.handlers.items():
            if pattern.endswith(".*"):
                prefix = pattern[:-2]
                if event.event_type.startswith(prefix):
                    return handler
        
        # Try provider-specific default handler
        provider_default = f"{event.provider}.*"
        if provider_default in self.handlers:
            return self.handlers[provider_default]
        
        # Try global default handler
        return self.handlers.get("*")

    async def _execute_handler(
        self, 
        handler: WebhookHandler, 
        event: WebhookEvent
    ) -> Any:
        """
        Execute a handler, handling both sync and async handlers.
        
        Args:
            handler: The handler function.
            event: The webhook event.
            
        Returns:
            The handler's return value.
        """
        import asyncio
        
        result = handler(event)
        if asyncio.iscoroutine(result):
            return await result
        return result
