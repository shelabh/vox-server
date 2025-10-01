"""Session schemas."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class SessionCreate(BaseModel):
    """Session creation schema."""
    scenario: str = Field(..., description="The scenario for the practice session")
    user_id: Optional[UUID] = Field(None, description="Optional user ID")


class SessionUpdate(BaseModel):
    """Session update schema."""
    scenario: Optional[str] = None
    status: Optional[str] = None


class PresignedUploadResponse(BaseModel):
    """Presigned upload URL response."""
    upload_url: str
    method: str = "PUT"
    headers: Dict[str, str]


class SessionComplete(BaseModel):
    """Session completion notification."""
    audio_url: str
    duration_seconds: float


class SessionStatus(BaseModel):
    """Session status response."""
    status: str
    stage: Optional[str] = None
    progress: Optional[int] = None


class WordTimestamp(BaseModel):
    """Word-level timestamp information."""
    word: str
    start: float
    end: float
    confidence: float


class STTMeta(BaseModel):
    """STT metadata schema."""
    word_timestamps: List[WordTimestamp]
    language: Optional[str] = None
    confidence: Optional[float] = None
    duration: Optional[float] = None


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


class Feedback(BaseModel):
    """Complete feedback schema."""
    grammar: List[GrammarFeedback]
    vocabulary: List[VocabularyFeedback]
    filler_counts: Dict[str, int]
    tone: ToneFeedback
    pronunciation: List[PronunciationFeedback]
    fluency_score: float


class Session(BaseModel):
    """Session response schema."""
    id: UUID
    user_id: Optional[UUID] = None
    scenario: str
    audio_url: Optional[str] = None
    audio_duration_seconds: Optional[Decimal] = None
    stt_transcript: Optional[str] = None
    stt_meta: Optional[STTMeta] = None
    feedback: Optional[Feedback] = None
    fluency_score: Optional[Decimal] = None
    filler_counts: Optional[Dict[str, int]] = None
    status: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class SessionList(BaseModel):
    """Paginated session list response."""
    sessions: List[Session]
    total: int
    limit: int
    offset: int
