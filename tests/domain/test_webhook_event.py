"""
Tests for WebhookEvent entity.

Tests the domain entity logic including state transitions,
idempotency key generation, and retry logic.
"""

import pytest
from datetime import datetime
from uuid import UUID

from app.domain.entities.webhook_event import WebhookEvent, WebhookEventStatus


class TestWebhookEvent:
    """Tests for WebhookEvent entity."""

    def test_create_event_with_defaults(self):
        """Test creating an event with default values."""
        event = WebhookEvent(
            provider="stripe",
            event_type="payment.completed",
            payload={"amount": 100}
        )
        
        assert event.provider == "stripe"
        assert event.event_type == "payment.completed"
        assert event.payload == {"amount": 100}
        assert event.status == WebhookEventStatus.RECEIVED
        assert event.retry_count == 0
        assert event.error_message is None
        assert event.processed_at is None
        assert isinstance(event.id, UUID)
        assert isinstance(event.created_at, datetime)
        assert event.idempotency_key is not None

    def test_idempotency_key_generation(self):
        """Test that idempotency keys are consistent for same inputs."""
        event1 = WebhookEvent(
            provider="stripe",
            event_type="payment.completed",
            payload={"amount": 100}
        )
        event2 = WebhookEvent(
            provider="stripe",
            event_type="payment.completed",
            payload={"amount": 100}
        )
        
        assert event1.idempotency_key == event2.idempotency_key

    def test_different_payloads_generate_different_keys(self):
        """Test that different payloads generate different keys."""
        event1 = WebhookEvent(
            provider="stripe",
            event_type="payment.completed",
            payload={"amount": 100}
        )
        event2 = WebhookEvent(
            provider="stripe",
            event_type="payment.completed",
            payload={"amount": 200}
        )
        
        assert event1.idempotency_key != event2.idempotency_key

    def test_mark_processing(self):
        """Test marking an event as processing."""
        event = WebhookEvent(
            provider="stripe",
            event_type="payment.completed",
            payload={}
        )
        
        event.mark_processing()
        
        assert event.status == WebhookEventStatus.PROCESSING

    def test_mark_processed(self):
        """Test marking an event as processed."""
        event = WebhookEvent(
            provider="stripe",
            event_type="payment.completed",
            payload={}
        )
        
        event.mark_processed()
        
        assert event.status == WebhookEventStatus.PROCESSED
        assert event.processed_at is not None

    def test_mark_failed(self):
        """Test marking an event as failed."""
        event = WebhookEvent(
            provider="stripe",
            event_type="payment.completed",
            payload={}
        )
        
        event.mark_failed("Some error occurred")
        
        assert event.status == WebhookEventStatus.FAILED
        assert event.error_message == "Some error occurred"
        assert event.processed_at is not None

    def test_increment_retry(self):
        """Test incrementing retry count."""
        event = WebhookEvent(
            provider="stripe",
            event_type="payment.completed",
            payload={}
        )
        
        assert event.retry_count == 0
        event.increment_retry()
        assert event.retry_count == 1
        event.increment_retry()
        assert event.retry_count == 2

    def test_can_retry_when_failed(self):
        """Test can_retry for failed events under retry limit."""
        event = WebhookEvent(
            provider="stripe",
            event_type="payment.completed",
            payload={}
        )
        event.mark_failed("Error")
        
        assert event.can_retry(max_retries=3) is True
        
        event.increment_retry()
        # Should still be true as retry_count (1) < max_retries (3)
        assert event.can_retry(max_retries=3) is True

    def test_cannot_retry_after_max_retries(self):
        """Test can_retry respects max retries."""
        event = WebhookEvent(
            provider="stripe",
            event_type="payment.completed",
            payload={}
        )
        event.retry_count = 3
        event.mark_failed("Error")
        
        assert event.can_retry(max_retries=3) is False

    def test_reset_for_retry(self):
        """Test resetting event state for retry."""
        event = WebhookEvent(
            provider="stripe",
            event_type="payment.completed",
            payload={}
        )
        event.mark_failed("Error")
        event.increment_retry()
        
        event.reset_for_retry()
        
        assert event.status == WebhookEventStatus.RECEIVED
        assert event.error_message is None
        assert event.processed_at is None
        assert event.retry_count == 1  # Retry count preserved
