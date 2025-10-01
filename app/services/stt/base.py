"""Base STT adapter interface."""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional

from pydantic import BaseModel


class WordTimestamp(BaseModel):
    """Word-level timestamp information."""
    word: str
    start: float
    end: float
    confidence: float


class STTResult(BaseModel):
    """STT processing result."""
    transcript: str
    word_timestamps: List[WordTimestamp]
    language: Optional[str] = None
    confidence: Optional[float] = None
    duration: Optional[float] = None
    raw_metadata: Optional[Dict] = None


class STTAdapter(ABC):
    """Abstract base class for STT adapters."""
    
    @abstractmethod
    async def transcribe(
        self, 
        audio_url: str, 
        language: Optional[str] = None
    ) -> STTResult:
        """
        Transcribe audio from URL.
        
        Args:
            audio_url: URL to the audio file
            language: Optional language hint
            
        Returns:
            STTResult with transcript and metadata
        """
        pass
    
    @abstractmethod
    async def transcribe_file(
        self, 
        file_path: str, 
        language: Optional[str] = None
    ) -> STTResult:
        """
        Transcribe audio from local file.
        
        Args:
            file_path: Path to local audio file
            language: Optional language hint
            
        Returns:
            STTResult with transcript and metadata
        """
        pass
