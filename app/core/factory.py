from app.application.use_cases.process_webhook import ProcessWebhookUseCase
from app.application.handlers import handle_generic_event, forward_to_dotnet_backend
from app.domain.repositories.webhook_repository import WebhookRepository
from app.core.config import get_settings


def create_process_webhook_use_case(repository: WebhookRepository) -> ProcessWebhookUseCase:
    settings = get_settings()
    
    use_case = ProcessWebhookUseCase(
        repository=repository,
        max_retries=settings.max_retries
    )
    
    use_case.register_handler("*", forward_to_dotnet_backend)
    
    return use_case
