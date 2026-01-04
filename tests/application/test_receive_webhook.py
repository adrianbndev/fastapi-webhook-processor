"""
Tests for ReceiveWebhookUseCase.

Tests the webhook reception logic including signature validation,
idempotency checks, and persistence.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from app.application.use_cases.receive_webhook import ReceiveWebhookUseCase
from app.domain.entities.webhook_event import WebhookEvent, WebhookEventStatus


class MockRepository:
    """Mock repository for testing."""
    
    def __init__(self):
        self.events = {}
        self.save = AsyncMock(side_effect=self._save)
        self.get_by_idempotency_key = AsyncMock(return_value=None)
    
    async def _save(self, event: WebhookEvent) -> WebhookEvent:
        self.events[str(event.id)] = event
        return event


class MockValidator:
    """Mock validator for testing."""
    
    def __init__(self, provider: str = "test", should_pass: bool = True):
        self._provider = provider
        self._should_pass = should_pass
    
    @property
    def provider_name(self) -> str:
        return self._provider
    
    async def validate_signature(self, payload: bytes, signature: str, **kwargs) -> bool:
        return self._should_pass


@pytest.fixture
def repository():
    return MockRepository()


@pytest.fixture
def validators():
    return {
        "stripe": MockValidator("stripe", should_pass=True),
        "test": MockValidator("test", should_pass=True),
    }


@pytest.fixture
def use_case(repository, validators):
    return ReceiveWebhookUseCase(repository=repository, validators=validators)


class TestReceiveWebhookUseCase:
    """Tests for ReceiveWebhookUseCase."""

    @pytest.mark.asyncio
    async def test_receive_webhook_success(self, use_case, repository):
        """Test successful webhook reception."""
        result = await use_case.execute(
            provider="stripe",
            event_type="payment.completed",
            payload={"amount": 100},
            raw_body=b'{"amount": 100}',
            signature="test_signature",
        )
        
        assert result.success is True
        assert result.event is not None
        assert result.event.provider == "stripe"
        assert result.event.event_type == "payment.completed"
        assert result.is_duplicate is False
        repository.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_receive_webhook_duplicate(self, use_case, repository):
        """Test receiving a duplicate webhook."""
        existing_event = WebhookEvent(
            provider="stripe",
            event_type="payment.completed",
            payload={"amount": 100}
        )
        repository.get_by_idempotency_key = AsyncMock(return_value=existing_event)
        
        result = await use_case.execute(
            provider="stripe",
            event_type="payment.completed",
            payload={"amount": 100},
            raw_body=b'{"amount": 100}',
            signature="test_signature",
        )
        
        assert result.success is True
        assert result.is_duplicate is True
        assert result.event.id == existing_event.id
        repository.save.assert_not_called()

    @pytest.mark.asyncio
    async def test_receive_webhook_invalid_signature(self, use_case, validators):
        """Test webhook with invalid signature."""
        validators["stripe"] = MockValidator("stripe", should_pass=False)
        
        result = await use_case.execute(
            provider="stripe",
            event_type="payment.completed",
            payload={"amount": 100},
            raw_body=b'{"amount": 100}',
            signature="invalid_signature",
        )
        
        assert result.success is False
        assert "signature" in result.message.lower()

    @pytest.mark.asyncio
    async def test_receive_webhook_without_required_signature(self, use_case):
        """Test webhook without signature when provider requires it."""
        result = await use_case.execute(
            provider="stripe",
            event_type="payment.completed",
            payload={"amount": 100},
            raw_body=b'{"amount": 100}',
            # No signature provided
        )
        
        assert result.success is False
        assert "signature required" in result.message.lower()

    @pytest.mark.asyncio
    async def test_receive_webhook_unknown_provider(self, use_case, repository):
        """Test webhook from unknown provider (no validator)."""
        result = await use_case.execute(
            provider="unknown",
            event_type="some.event",
            payload={"data": "test"},
            raw_body=b'{"data": "test"}',
        )
        
        # Should succeed without validation for unknown providers
        assert result.success is True
        repository.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_receive_webhook_with_correlation_id(self, use_case, repository):
        """Test webhook with correlation ID."""
        result = await use_case.execute(
            provider="test",
            event_type="test.event",
            payload={"test": True},
            raw_body=b'{"test": true}',
            signature="test",
            correlation_id="req-123",
        )
        
        assert result.success is True
        assert result.event.correlation_id == "req-123"
