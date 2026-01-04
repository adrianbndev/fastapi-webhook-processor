"""
Celery Tasks - Background webhook processing with retry logic.

Provides Celery tasks for async webhook processing with
exponential backoff retry strategy.
"""

import asyncio
from typing import Any
from uuid import UUID

from celery import Celery
from celery.utils.log import get_task_logger

from app.core.config import get_settings


settings = get_settings()
logger = get_task_logger(__name__)

# Create Celery application
celery_app = Celery(
    "webhook_worker",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes max per task
    task_soft_time_limit=240,  # Soft limit 4 minutes
    worker_prefetch_multiplier=1,  # Process one task at a time
    task_acks_late=True,  # Ack after task completion
    task_reject_on_worker_lost=True,  # Requeue if worker dies
)


def calculate_backoff(retry_count: int, base_delay: int = 60, max_delay: int = 3600) -> int:
    """
    Calculate exponential backoff delay.
    
    Args:
        retry_count: Current retry attempt number.
        base_delay: Base delay in seconds.
        max_delay: Maximum delay in seconds.
        
    Returns:
        Delay in seconds.
    """
    delay = base_delay * (2 ** retry_count)
    return min(delay, max_delay)


@celery_app.task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=3600,
    retry_jitter=True,
    max_retries=3,
    name="process_webhook"
)
def process_webhook_task(self, event_id: str) -> dict[str, Any]:
    """
    Celery task for processing webhooks.
    
    Uses exponential backoff for retries.
    
    Args:
        event_id: UUID string of the webhook event.
        
    Returns:
        Result dictionary with status and message.
    """
    logger.info(f"Processing webhook event: {event_id}")
    
    try:
        # Run the async processing in a new event loop
        result = asyncio.run(_process_webhook_async(UUID(event_id)))
        
        if result["success"]:
            logger.info(f"Successfully processed webhook: {event_id}")
            return result
        else:
            # If should retry, raise exception to trigger Celery retry
            if result.get("should_retry", False):
                raise Exception(result["message"])
            return result
            
    except Exception as e:
        logger.error(f"Error processing webhook {event_id}: {str(e)}")
        # Calculate retry delay
        retry_count = self.request.retries
        countdown = calculate_backoff(retry_count, settings.retry_base_delay, settings.retry_max_delay)
        
        # Raise for retry with calculated countdown
        raise self.retry(countdown=countdown, exc=e)


async def _process_webhook_async(event_id: UUID) -> dict[str, Any]:
    """
    Async helper for processing webhooks.
    
    Sets up the repository and use case, then executes processing.
    
    Args:
        event_id: UUID of the webhook event.
        
    Returns:
        Result dictionary.
    """
    from app.infrastructure.db.session import get_session
    from app.infrastructure.db.repositories import SQLAlchemyWebhookRepository
    # Import the factory instead of the class directly
    from app.core.factory import create_process_webhook_use_case
    
    async with get_session() as session:
        repository = SQLAlchemyWebhookRepository(session)
        # Use the factory to ensure all handlers are registered
        use_case = create_process_webhook_use_case(repository)
        
        result = await use_case.execute(event_id)
        
        return {
            "success": result.success,
            "message": result.message,
            "should_retry": result.should_retry,
            "event_id": str(event_id),
        }


@celery_app.task(name="retry_failed_webhooks")
def retry_failed_webhooks_task() -> dict[str, Any]:
    """
    Periodic task to retry failed webhooks.
    
    Finds all failed webhooks that haven't exceeded retry limit
    and queues them for reprocessing.
    
    Returns:
        Summary of queued retries.
    """
    logger.info("Checking for failed webhooks to retry")
    
    result = asyncio.run(_retry_failed_webhooks_async())
    return result


async def _retry_failed_webhooks_async() -> dict[str, Any]:
    """
    Async helper for retrying failed webhooks.
    
    Returns:
        Summary of queued retries.
    """
    from app.infrastructure.db.session import get_session
    from app.infrastructure.db.repositories import SQLAlchemyWebhookRepository
    
    async with get_session() as session:
        repository = SQLAlchemyWebhookRepository(session)
        failed_events = await repository.get_failed_events(
            max_retries=settings.max_retries,
            limit=100
        )
        
        queued = 0
        for event in failed_events:
            process_webhook_task.delay(str(event.id))
            queued += 1
        
        logger.info(f"Queued {queued} failed webhooks for retry")
        
        return {
            "queued": queued,
            "message": f"Queued {queued} failed webhooks for retry"
        }


# Celery Beat schedule for periodic tasks
celery_app.conf.beat_schedule = {
    "retry-failed-webhooks": {
        "task": "retry_failed_webhooks",
        "schedule": 300.0,  # Every 5 minutes
    },
}
