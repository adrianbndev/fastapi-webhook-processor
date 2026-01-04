from typing import Annotated, Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, Header, HTTPException, Request, BackgroundTasks
from fastapi.responses import JSONResponse

from app.api.dependencies import (
    get_receive_webhook_use_case,
    get_process_webhook_use_case,
    get_webhook_repository,
    get_raw_body,
    get_correlation_id,
)
from app.application.dto.webhook_dto import (
    WebhookReceiveResponse,
    WebhookStatusResponse,
    WebhookErrorResponse,
)
from app.application.use_cases.receive_webhook import ReceiveWebhookUseCase
from app.application.use_cases.process_webhook import ProcessWebhookUseCase
from app.domain.repositories.webhook_repository import WebhookRepository


router = APIRouter(prefix="/webhooks", tags=["Webhooks"])
logger = structlog.get_logger(__name__)


@router.post(
    "/{provider}",
    response_model=WebhookReceiveResponse,
    responses={
        400: {"model": WebhookErrorResponse, "description": "Invalid request"},
        401: {"model": WebhookErrorResponse, "description": "Invalid signature"},
        409: {"model": WebhookReceiveResponse, "description": "Duplicate webhook"},
    },
    summary="Receive Webhook",
    description="Receive and process a webhook from an external provider."
)
async def receive_webhook(
    provider: str,
    request: Request,
    background_tasks: BackgroundTasks,
    raw_body: Annotated[bytes, Depends(get_raw_body)],
    receive_use_case: Annotated[ReceiveWebhookUseCase, Depends(get_receive_webhook_use_case)],
    process_use_case: Annotated[ProcessWebhookUseCase, Depends(get_process_webhook_use_case)],
    correlation_id: Annotated[str | None, Depends(get_correlation_id)] = None,
    x_stripe_signature: Annotated[str | None, Header(alias="Stripe-Signature")] = None,
    x_hub_signature: Annotated[str | None, Header(alias="X-Hub-Signature-256")] = None,
) -> WebhookReceiveResponse:
    log = logger.bind(provider=provider, correlation_id=correlation_id)
    log.info("Webhook received")

    try:
        payload = await request.json()
    except Exception as e:
        log.warning("Invalid JSON payload", error=str(e))
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_json", "message": "Request body is not valid JSON"}
        )

    signature = None
    if provider == "stripe":
        signature = x_stripe_signature
    elif provider == "github":
        signature = x_hub_signature
    else:
        signature = request.headers.get("X-Webhook-Signature")

    event_type = _extract_event_type(provider, payload)

    result = await receive_use_case.execute(
        provider=provider,
        event_type=event_type,
        payload=payload,
        raw_body=raw_body,
        signature=signature,
        correlation_id=correlation_id,
    )

    if not result.success:
        log.warning("Webhook validation failed", message=result.message)
        if "signature" in result.message.lower():
            raise HTTPException(
                status_code=401,
                detail={"error": "invalid_signature", "message": result.message}
            )
        raise HTTPException(
            status_code=400,
            detail={"error": "validation_error", "message": result.message}
        )

    if not result.is_duplicate and result.event:
        log.info("Queueing webhook for processing", event_id=str(result.event.id))
        background_tasks.add_task(
            _process_webhook_background,
            process_use_case,
            result.event.id
        )

    response = WebhookReceiveResponse(
        id=result.event.id,
        status=result.event.status.value,
        message=result.message,
        idempotency_key=result.event.idempotency_key,
    )

    if result.is_duplicate:
        return response
    
    return response


@router.get(
    "/{event_id}",
    response_model=WebhookStatusResponse,
    responses={
        404: {"model": WebhookErrorResponse, "description": "Event not found"},
    },
    summary="Get Webhook Status",
    description="Get the current status of a webhook event."
)
async def get_webhook_status(
    event_id: UUID,
    repository: Annotated[WebhookRepository, Depends(get_webhook_repository)],
) -> WebhookStatusResponse:
    event = await repository.get_by_id(event_id)
    
    if not event:
        raise HTTPException(
            status_code=404,
            detail={"error": "not_found", "message": f"Event not found: {event_id}"}
        )
    
    return WebhookStatusResponse(
        id=event.id,
        provider=event.provider,
        event_type=event.event_type,
        status=event.status.value,
        created_at=event.created_at,
        processed_at=event.processed_at,
        retry_count=event.retry_count,
        error_message=event.error_message,
    )


def _extract_event_type(provider: str, payload: dict[str, Any]) -> str:
    if provider == "stripe":
        return payload.get("type", "unknown")
    elif provider == "github":
        return payload.get("action", payload.get("event", "unknown"))
    else:
        return payload.get("event_type", payload.get("type", "unknown"))


async def _process_webhook_background(
    use_case: ProcessWebhookUseCase,
    event_id: UUID
) -> None:
    log = logger.bind(event_id=str(event_id))
    log.info("Processing webhook in background")
    
    try:
        result = await use_case.execute(event_id)
        if result.success:
            log.info("Webhook processed successfully")
        else:
            log.warning("Webhook processing failed", message=result.message)
    except Exception as e:
        log.error("Webhook processing error", error=str(e))
