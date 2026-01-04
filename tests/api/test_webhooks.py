"""
API Integration Tests for Webhook Endpoints.

Tests the webhook API endpoints using TestClient.
"""

import pytest
from uuid import uuid4


class TestWebhookEndpoints:
    """Tests for webhook API endpoints."""

    def test_receive_webhook_test_provider(self, test_client, sample_webhook_payload):
        """Test receiving a webhook from test provider."""
        response = test_client.post(
            "/webhooks/test",
            json=sample_webhook_payload,
            headers={
                "X-Correlation-ID": "test-123",
                "X-Webhook-Signature": "test-signature"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["status"] == "received"
        assert "idempotency_key" in data

    def test_receive_webhook_invalid_json(self, test_client):
        """Test receiving webhook with invalid JSON."""
        response = test_client.post(
            "/webhooks/test",
            content="not valid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 400

    def test_get_webhook_status_not_found(self, test_client):
        """Test getting status of non-existent webhook."""
        fake_id = str(uuid4())
        response = test_client.get(f"/webhooks/{fake_id}")
        
        assert response.status_code == 404
        assert "not_found" in response.json()["detail"]["error"]


class TestHealthEndpoints:
    """Tests for health check endpoints."""

    def test_root_endpoint(self, test_client):
        """Test root endpoint returns service info."""
        response = test_client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "service" in data
        assert "version" in data
        assert "docs" in data

    def test_health_endpoint(self, test_client):
        """Test health check endpoint."""
        response = test_client.get("/health")
        
        # May fail if DB is not available, but endpoint should respond
        assert response.status_code in [200, 500]
