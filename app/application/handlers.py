import structlog
from typing import Any

import httpx

from app.domain.entities.webhook_event import WebhookEvent


logger = structlog.get_logger(__name__)


async def handle_generic_event(event: WebhookEvent) -> dict[str, Any]:
    logger.info(
        "Processing generic event", 
        event_id=str(event.id), 
        type=event.event_type
    )
    return {"status": "logged", "type": event.event_type}


async def forward_to_dotnet_backend(event: WebhookEvent) -> dict[str, Any]:
    BACKEND_URL = "http://localhost:5000/api/webhooks/receive"
    
    logger.info("Forwarding event to .NET backend", url=BACKEND_URL)
    
    return {"status": "forwarded", "backend": "dotnet"}
