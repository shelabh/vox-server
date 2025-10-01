"""Session model."""

from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    CheckConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PostgresUUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class Session(Base):
    """Session model for audio processing sessions."""
    
    __tablename__ = "sessions"
    
    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    scenario = Column(Text, nullable=False)
    audio_url = Column(Text, nullable=True)
    audio_duration_seconds = Column(Numeric, nullable=True)
    stt_transcript = Column(Text, nullable=True)
    stt_meta = Column(JSONB, nullable=True)
    feedback = Column(JSONB, nullable=True)
    fluency_score = Column(Numeric, nullable=True)
    filler_counts = Column(JSONB, nullable=True)
    status = Column(
        String(20),
        CheckConstraint(
            "status IN ('created', 'uploaded', 'processing', 'done', 'failed')"
        ),
        default="created",
        nullable=False,
    )
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="sessions")
    
    def __repr__(self) -> str:
        return f"<Session(id={self.id}, status={self.status}, scenario={self.scenario})>"
