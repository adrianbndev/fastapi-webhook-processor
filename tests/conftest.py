"""
Pytest Configuration and Fixtures.

Provides shared fixtures for testing including test client,
mock database, and common test data.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.api.dependencies import get_db_session, get_webhook_repository
from app.domain.entities.webhook_event import WebhookEvent, WebhookEventStatus


class MockRepository:
    """In-memory mock repository for testing."""
    
    def __init__(self):
        self.events: dict[str, WebhookEvent] = {}
    
    async def save(self, event: WebhookEvent) -> WebhookEvent:
        self.events[str(event.id)] = event
        return event
    
    async def get_by_id(self, event_id):
        return self.events.get(str(event_id))
    
    async def exists_by_idempotency_key(self, key: str) -> bool:
        return any(e.idempotency_key == key for e in self.events.values())
    
    async def get_by_idempotency_key(self, key: str):
        for event in self.events.values():
            if event.idempotency_key == key:
                return event
        return None
    
    async def update_status(self, event_id, status, error_message=None):
        event = self.events.get(str(event_id))
        if event:
            event.status = status
            if error_message:
                event.error_message = error_message
        return event
    
    async def get_pending_events(self, limit=100):
        return [e for e in self.events.values() 
                if e.status == WebhookEventStatus.RECEIVED][:limit]
    
    async def get_failed_events(self, max_retries=3, limit=100):
        return [e for e in self.events.values()
                if e.status == WebhookEventStatus.FAILED 
                and e.retry_count < max_retries][:limit]


@pytest.fixture
def mock_repository():
    """Create a mock repository."""
    return MockRepository()


@pytest.fixture
def mock_session():
    """Create a mock database session."""
    return MagicMock()


@pytest.fixture
def test_client(mock_repository, mock_session):
    """Create a test client with mocked dependencies."""
    
    async def override_get_db_session():
        yield mock_session
    
    def override_get_webhook_repository():
        return mock_repository
    
    app.dependency_overrides[get_db_session] = override_get_db_session
    app.dependency_overrides[get_webhook_repository] = lambda: mock_repository
    
    with TestClient(app) as client:
        yield client
    
    app.dependency_overrides.clear()


@pytest.fixture
def sample_webhook_payload():
    """Sample webhook payload for testing."""
    return {
        "event_type": "payment.completed",
        "data": {
            "id": "pay_123",
            "amount": 9900,
            "currency": "usd"
        }
    }


@pytest.fixture
def sample_stripe_payload():
    """Sample Stripe webhook payload."""
    return {
        "id": "evt_123",
        "type": "payment_intent.succeeded",
        "data": {
            "object": {
                "id": "pi_123",
                "amount": 9900
            }
        }
    }
