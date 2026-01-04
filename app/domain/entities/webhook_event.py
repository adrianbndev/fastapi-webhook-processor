"""
WebhookEvent Entity - Core domain model for webhook events.

This entity is framework-agnostic and contains the core business logic
for webhook events without any infrastructure dependencies.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import UUID, uuid4


class WebhookEventStatus(str, Enum):
    """Status states for a webhook event lifecycle."""
    
    RECEIVED = "received"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


@dataclass
class WebhookEvent:
    """
    Domain entity representing a webhook event.
    
    This is the core business object that represents an incoming webhook
    from an external provider. It tracks the full lifecycle of the event
    from reception through processing.
    """
    
    provider: str
    event_type: str
    payload: dict[str, Any]
    signature: Optional[str] = None
    id: UUID = field(default_factory=uuid4)
    status: WebhookEventStatus = WebhookEventStatus.RECEIVED
    idempotency_key: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    processed_at: Optional[datetime] = None
    retry_count: int = 0
    error_message: Optional[str] = None
    correlation_id: Optional[str] = None

    def __post_init__(self) -> None:
        """Generate idempotency key if not provided."""
        if self.idempotency_key is None:
            # Create idempotency key from provider + event_type + payload hash
            import hashlib
            import json
            payload_str = json.dumps(self.payload, sort_keys=True)
            hash_input = f"{self.provider}:{self.event_type}:{payload_str}"
            self.idempotency_key = hashlib.sha256(hash_input.encode()).hexdigest()

    def mark_processing(self) -> None:
        """Mark the event as currently being processed."""
        self.status = WebhookEventStatus.PROCESSING

    def mark_processed(self) -> None:
        """Mark the event as successfully processed."""
        self.status = WebhookEventStatus.PROCESSED
        self.processed_at = datetime.utcnow()

    def mark_failed(self, error_message: str) -> None:
        """Mark the event as failed with an error message."""
        self.status = WebhookEventStatus.FAILED
        self.error_message = error_message
        self.processed_at = datetime.utcnow()

    def increment_retry(self) -> None:
        """Increment the retry counter."""
        self.retry_count += 1

    def can_retry(self, max_retries: int = 3) -> bool:
        """Check if the event can be retried."""
        return self.retry_count < max_retries and self.status == WebhookEventStatus.FAILED

    def reset_for_retry(self) -> None:
        """Reset the event status for a retry attempt."""
        self.status = WebhookEventStatus.RECEIVED
        self.error_message = None
        self.processed_at = None
