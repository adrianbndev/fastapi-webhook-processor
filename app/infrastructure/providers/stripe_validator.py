"""
Stripe Webhook Validator - Validates Stripe webhook signatures.

Uses HMAC-SHA256 to verify that webhooks are authentically from Stripe.
"""

import hashlib
import hmac
import time
from typing import Any

import structlog

from app.domain.services.webhook_validator import WebhookValidator, ValidationError
from app.core.config import get_settings


logger = structlog.get_logger(__name__)


class StripeWebhookValidator(WebhookValidator):
    """
    Stripe webhook signature validator.
    
    Validates webhooks using Stripe's signature scheme:
    - Extract timestamp and signatures from header
    - Compute expected signature
    - Compare with provided signatures
    - Check timestamp freshness
    """

    def __init__(self, webhook_secret: str | None = None, tolerance: int = 300):
        """
        Initialize the validator.
        
        Args:
            webhook_secret: Stripe webhook signing secret.
            tolerance: Timestamp tolerance in seconds (default: 5 minutes).
        """
        settings = get_settings()
        self._secret = webhook_secret or settings.stripe_webhook_secret
        self._tolerance = tolerance

    @property
    def provider_name(self) -> str:
        """Get the provider name."""
        return "stripe"

    async def validate_signature(
        self,
        payload: bytes,
        signature: str,
        **kwargs: Any
    ) -> bool:
        """
        Validate the Stripe webhook signature.
        
        The signature header format is:
        t=timestamp,v1=signature1,v1=signature2,...
        
        Args:
            payload: Raw request body.
            signature: Stripe-Signature header value.
            
        Returns:
            True if signature is valid.
            
        Raises:
            ValidationError: If signature format is invalid or validation fails.
        """
        if not self._secret:
            logger.warning("Stripe webhook secret not configured")
            raise ValidationError(
                "Stripe webhook secret not configured",
                provider=self.provider_name
            )

        try:
            # Parse the signature header
            elements = signature.split(",")
            timestamp = None
            signatures = []
            
            for element in elements:
                key, value = element.split("=", 1)
                if key == "t":
                    timestamp = int(value)
                elif key == "v1":
                    signatures.append(value)

            if not timestamp or not signatures:
                raise ValidationError(
                    "Invalid signature header format",
                    provider=self.provider_name
                )

            # Check timestamp freshness
            if abs(time.time() - timestamp) > self._tolerance:
                logger.warning(
                    "Webhook timestamp too old",
                    timestamp=timestamp,
                    tolerance=self._tolerance
                )
                raise ValidationError(
                    "Webhook timestamp too old",
                    provider=self.provider_name
                )

            # Compute expected signature
            signed_payload = f"{timestamp}.".encode() + payload
            expected_signature = hmac.new(
                self._secret.encode(),
                signed_payload,
                hashlib.sha256
            ).hexdigest()

            # Compare signatures
            for sig in signatures:
                if hmac.compare_digest(expected_signature, sig):
                    logger.debug("Stripe signature validated successfully")
                    return True

            logger.warning("No matching signature found")
            return False

        except ValueError as e:
            raise ValidationError(
                f"Failed to parse signature: {str(e)}",
                provider=self.provider_name
            )


class MockWebhookValidator(WebhookValidator):
    """
    Mock webhook validator for testing.
    
    Always returns a configurable validation result.
    """

    def __init__(self, provider: str = "test", should_pass: bool = True):
        """
        Initialize the mock validator.
        
        Args:
            provider: Provider name to report.
            should_pass: Whether validation should pass.
        """
        self._provider = provider
        self._should_pass = should_pass

    @property
    def provider_name(self) -> str:
        """Get the provider name."""
        return self._provider

    async def validate_signature(
        self,
        payload: bytes,
        signature: str,
        **kwargs: Any
    ) -> bool:
        """Always returns the configured result."""
        return self._should_pass
