"""
WebhookValidator Interface - Abstract service for webhook signature validation.

This interface defines the contract for validating webhook signatures
from different providers without specifying implementation details.
"""

from abc import ABC, abstractmethod
from typing import Any


class WebhookValidator(ABC):
    """
    Abstract validator interface for webhook signature verification.
    
    Implementations of this interface handle provider-specific signature
    validation logic while the domain layer remains decoupled from
    provider details.
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """
        Get the name of the provider this validator handles.
        
        Returns:
            The provider name (e.g., 'stripe', 'github').
        """
        pass

    @abstractmethod
    async def validate_signature(
        self,
        payload: bytes,
        signature: str,
        **kwargs: Any
    ) -> bool:
        """
        Validate the webhook signature.
        
        Args:
            payload: The raw request body as bytes.
            signature: The signature header value from the webhook request.
            **kwargs: Additional provider-specific parameters.
            
        Returns:
            True if the signature is valid, False otherwise.
        """
        pass


class ValidationError(Exception):
    """Exception raised when webhook validation fails."""
    
    def __init__(self, message: str, provider: str = "unknown") -> None:
        self.message = message
        self.provider = provider
        super().__init__(f"[{provider}] {message}")
