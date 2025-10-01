"""Celery tasks for audio processing."""

from uuid import UUID

from celery import current_task
from sqlalchemy.orm import Session

from app.core.celery import celery
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.session import Session as SessionModel
from app.services.processing.audio_processor import AudioProcessor

logger = get_logger(__name__)


@celery.task(bind=True)
def process_audio_task(self, session_id: str, audio_url: str, scenario: str):
    """
    Celery task for processing audio.
    
    Args:
        session_id: Session ID
        audio_url: URL to audio file
        scenario: Practice scenario
    """
    db = SessionLocal()
    try:
        logger.info("Starting Celery audio processing", 
                   session_id=session_id, task_id=self.request.id)
        
        # Update task progress
        self.update_state(state="PROGRESS", meta={"stage": "stt", "progress": 0})
        
        # Get session from database
        db_session = db.query(SessionModel).filter(SessionModel.id == UUID(session_id)).first()
        if not db_session:
            logger.error("Session not found", session_id=session_id)
            return {"error": "Session not found"}
        
        # Update session status
        db_session.status = "processing"
        db.commit()
        
        # Update progress
        self.update_state(state="PROGRESS", meta={"stage": "stt", "progress": 25})
        
        # Process audio
        processor = AudioProcessor()
        result = processor.process_audio(
            audio_url=audio_url,
            scenario=scenario
        )
        
        # Update progress
        self.update_state(state="PROGRESS", meta={"stage": "llm", "progress": 75})
        
        # Update session with results
        db_session.stt_transcript = result["transcript"]
        db_session.stt_meta = result["stt_metadata"]
        db_session.feedback = result["llm_feedback"]
        db_session.fluency_score = result["llm_feedback"]["fluency_score"]
        db_session.filler_counts = result["deterministic_analysis"]["filler_counts"]
        db_session.status = "done"
        
        db.commit()
        
        logger.info("Celery audio processing completed", 
                   session_id=session_id, 
                   fluency_score=result["llm_feedback"]["fluency_score"])
        
        return {
            "status": "completed",
            "session_id": session_id,
            "fluency_score": result["llm_feedback"]["fluency_score"]
        }
        
    except Exception as e:
        logger.error("Celery audio processing failed", 
                    error=str(e), session_id=session_id)
        
        # Update session status to failed
        if db_session:
            db_session.status = "failed"
            db.commit()
        
        # Update task state
        self.update_state(
            state="FAILURE",
            meta={"error": str(e), "session_id": session_id}
        )
        raise
    
    finally:
        db.close()


@celery.task
def cleanup_old_sessions():
    """Cleanup old sessions and audio files."""
    # This would be implemented to clean up old sessions
    # based on retention policy
    pass
