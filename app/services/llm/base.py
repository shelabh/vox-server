"""Base LLM adapter interface."""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional

from pydantic import BaseModel


class GrammarFeedback(BaseModel):
    """Grammar feedback item."""
    issue: str
    suggestion: str
    confidence: float
    position: Optional[int] = None


class VocabularyFeedback(BaseModel):
    """Vocabulary feedback item."""
    word: str
    suggestion: Optional[str] = None
    level: str  # beginner, intermediate, advanced
    definition: Optional[str] = None


class PronunciationFeedback(BaseModel):
    """Pronunciation feedback item."""
    word: str
    issue: str
    suggestion: str
    confidence: float


class ToneFeedback(BaseModel):
    """Tone feedback."""
    overall_tone: str
    suggestions: List[str]
    confidence: float


class LLMFeedback(BaseModel):
    """Complete LLM feedback schema."""
    grammar: List[GrammarFeedback]
    vocabulary: List[VocabularyFeedback]
    filler_counts: Dict[str, int]
    tone: ToneFeedback
    pronunciation: List[PronunciationFeedback]
    fluency_score: float


class LLMAdapter(ABC):
    """Abstract base class for LLM adapters."""
    
    @abstractmethod
    async def generate_feedback(
        self,
        transcript: str,
        stt_metadata: Optional[Dict] = None,
        scenario: str = "general"
    ) -> LLMFeedback:
        """
        Generate structured feedback for a transcript.
        
        Args:
            transcript: The transcribed text
            stt_metadata: Optional STT metadata (word timestamps, confidence)
            scenario: The practice scenario (interview, presentation, etc.)
            
        Returns:
            LLMFeedback with structured analysis
        """
        pass
