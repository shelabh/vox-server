"""LLM adapter factory."""

from typing import Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.services.llm.base import LLMAdapter
from app.services.llm.openai_adapter import OpenAIGPTAdapter

logger = get_logger(__name__)


def create_llm_adapter(provider: Optional[str] = None) -> LLMAdapter:
    """
    Create LLM adapter based on provider.
    
    Args:
        provider: LLM provider name ('openai', 'local')
        
    Returns:
        LLMAdapter instance
        
    Raises:
        ValueError: If provider is not supported
    """
    provider = provider or settings.DEFAULT_LLM_PROVIDER
    
    if provider == "openai":
        if not settings.OPENAI_API_KEY:
            raise ValueError("OpenAI API key not configured")
        return OpenAIGPTAdapter()
    
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")


def get_available_providers() -> list[str]:
    """Get list of available LLM providers based on configuration."""
    providers = []
    
    if settings.OPENAI_API_KEY:
        providers.append("openai")
    
    return providers
