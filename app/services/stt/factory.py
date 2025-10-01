"""STT adapter factory."""

from typing import Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.services.stt.assemblyai_adapter import AssemblyAIAdapter
from app.services.stt.base import STTAdapter
from app.services.stt.openai_adapter import OpenAIWhisperAdapter

logger = get_logger(__name__)


def create_stt_adapter(provider: Optional[str] = None) -> STTAdapter:
    """
    Create STT adapter based on provider.
    
    Args:
        provider: STT provider name ('openai', 'assemblyai')
        
    Returns:
        STTAdapter instance
        
    Raises:
        ValueError: If provider is not supported
    """
    provider = provider or settings.DEFAULT_STT_PROVIDER
    
    if provider == "openai":
        if not settings.OPENAI_API_KEY:
            raise ValueError("OpenAI API key not configured")
        return OpenAIWhisperAdapter()
    
    elif provider == "assemblyai":
        if not settings.ASSEMBLYAI_API_KEY:
            raise ValueError("AssemblyAI API key not configured")
        return AssemblyAIAdapter()
    
    else:
        raise ValueError(f"Unsupported STT provider: {provider}")


def get_available_providers() -> list[str]:
    """Get list of available STT providers based on configuration."""
    providers = []
    
    if settings.OPENAI_API_KEY:
        providers.append("openai")
    
    if settings.ASSEMBLYAI_API_KEY:
        providers.append("assemblyai")
    
    return providers
