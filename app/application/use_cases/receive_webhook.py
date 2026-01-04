"""
ReceiveWebhookUseCase - Handles incoming webhook reception.

This use case orchestrates the initial processing of a webhook:
1. Validate the signature
2. Check idempotency
3. Persist the event
4. Queue for async processing
"""

import structlog
from typing import Optional
from uuid import UUID

from app.domain.entities.webhook_event import WebhookEvent, WebhookEventStatus
from app.domain.repositories.webhook_repository import WebhookRepository
from app.domain.services.webhook_validator import WebhookValidator, ValidationError


logger = structlog.get_logger(__name__)


class ReceiveWebhookResult:
    """Result object for the ReceiveWebhookUseCase."""
    
    def __init__(
        self,
        success: bool,
        event: Optional[WebhookEvent] = None,
        message: str = "",
        is_duplicate: bool = False
    ):
        self.success = success
        self.event = event
        self.message = message
        self.is_duplicate = is_duplicate


class ReceiveWebhookUseCase:
    """
    Use case for receiving and initially processing webhooks.
    
    Responsibilities:
    - Validate webhook signature using provider-specific validator
    - Check for duplicate events using idempotency key
    - Persist the event to the repository
    - Return appropriate result for the caller
    """

    def __init__(
        self,
        repository: WebhookRepository,
        validators: dict[str, WebhookValidator]
    ):
        """
        Initialize the use case.
        
        Args:
            repository: Repository for webhook persistence.
            validators: Dictionary of provider name -> validator instances.
        """
        self.repository = repository
        self.validators = validators

    async def execute(
        self,
        provider: str,
        event_type: str,
        payload: dict,
        raw_body: bytes,
        signature: Optional[str] = None,
        correlation_id: Optional[str] = None
    ) -> ReceiveWebhookResult:
        """
        Execute the receive webhook use case.
        
        Args:
            provider: Name of the webhook provider (e.g., 'stripe', 'github').
            event_type: Type of the webhook event.
            payload: Parsed payload dictionary.
            raw_body: Raw request body for signature validation.
            signature: Signature header value (if provided).
            correlation_id: Optional correlation ID for tracing.
            
        Returns:
            ReceiveWebhookResult with success status and event or error details.
        """
        log = logger.bind(
            provider=provider,
            event_type=event_type,
            correlation_id=correlation_id
        )
        
        log.info("Receiving webhook", has_signature=signature is not None)

        # Step 1: Validate signature if validator exists for provider
        validator = self.validators.get(provider)
        if validator and signature:
            try:
                is_valid = await validator.validate_signature(
                    payload=raw_body,
                    signature=signature
                )
                if not is_valid:
                    log.warning("Invalid webhook signature")
                    return ReceiveWebhookResult(
                        success=False,
                        message="Invalid webhook signature"
                    )
                log.debug("Signature validated successfully")
            except ValidationError as e:
                log.error("Signature validation error", error=str(e))
                return ReceiveWebhookResult(
                    success=False,
                    message=f"Signature validation failed: {e.message}"
                )
        elif validator and not signature:
            log.warning("Webhook received without signature but provider requires it")
            return ReceiveWebhookResult(
                success=False,
                message=f"Signature required for provider: {provider}"
            )

        # Step 2: Create webhook event entity
        event = WebhookEvent(
            provider=provider,
            event_type=event_type,
            payload=payload,
            signature=signature,
            correlation_id=correlation_id
        )

        # Step 3: Check idempotency
        existing = await self.repository.get_by_idempotency_key(event.idempotency_key)
        if existing:
            log.info(
                "Duplicate webhook detected",
                idempotency_key=event.idempotency_key,
                existing_id=str(existing.id)
            )
            return ReceiveWebhookResult(
                success=True,
                event=existing,
                message="Webhook already received",
                is_duplicate=True
            )

        # Step 4: Persist the event
        try:
            saved_event = await self.repository.save(event)
            log.info(
                "Webhook event saved",
                event_id=str(saved_event.id),
                idempotency_key=saved_event.idempotency_key
            )
            return ReceiveWebhookResult(
                success=True,
                event=saved_event,
                message="Webhook received successfully"
            )
        except Exception as e:
            log.error("Failed to save webhook event", error=str(e))
            return ReceiveWebhookResult(
                success=False,
                message=f"Failed to persist webhook: {str(e)}"
            )
