from typing import Annotated, AsyncGenerator

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.use_cases.receive_webhook import ReceiveWebhookUseCase
from app.application.use_cases.process_webhook import ProcessWebhookUseCase
from app.domain.repositories.webhook_repository import WebhookRepository
from app.domain.services.webhook_validator import WebhookValidator
from app.infrastructure.db.repositories import SQLAlchemyWebhookRepository
from app.infrastructure.db.session import get_session_factory
from app.infrastructure.providers.stripe_validator import (
    StripeWebhookValidator,
    MockWebhookValidator,
)
from app.core.config import get_settings


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    session_factory = get_session_factory()
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def get_webhook_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)]
) -> WebhookRepository:
    return SQLAlchemyWebhookRepository(session)


def get_webhook_validators() -> dict[str, WebhookValidator]:
    settings = get_settings()
    validators: dict[str, WebhookValidator] = {}
    
    if settings.stripe_webhook_secret:
        validators["stripe"] = StripeWebhookValidator()
    
    validators["test"] = MockWebhookValidator(provider="test", should_pass=True)
    
    return validators


def get_receive_webhook_use_case(
    repository: Annotated[WebhookRepository, Depends(get_webhook_repository)],
) -> ReceiveWebhookUseCase:
    validators = get_webhook_validators()
    return ReceiveWebhookUseCase(repository=repository, validators=validators)


from app.core.factory import create_process_webhook_use_case

def get_process_webhook_use_case(
    repository: Annotated[WebhookRepository, Depends(get_webhook_repository)],
) -> ProcessWebhookUseCase:
    return create_process_webhook_use_case(repository)


async def get_raw_body(request: Request) -> bytes:
    return await request.body()


def get_correlation_id(request: Request) -> str | None:
    return request.headers.get("X-Correlation-ID") or request.headers.get("X-Request-ID")
