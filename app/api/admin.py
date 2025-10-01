"""Admin API endpoints."""

from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user_id, get_database_session
from app.core.logging import get_logger
from app.models.session import Session as SessionModel
from app.schemas.session import SessionStatus
from app.services.processing.audio_processor import AudioProcessor

router = APIRouter(prefix="/api/admin", tags=["admin"])
logger = get_logger(__name__)


@router.post("/reprocess/{session_id}", response_model=SessionStatus)
async def reprocess_session(
    session_id: UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_database_session),
    current_user_id: str = Depends(get_current_user_id)
):
    """Reprocess a session (admin only)."""
    try:
        logger.info("Reprocessing session", session_id=str(session_id))
        
        # Get session from database
        db_session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if not db_session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        if not db_session.audio_url:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Session has no audio URL"
            )
        
        # Reset session status
        db_session.status = "processing"
        db_session.stt_transcript = None
        db_session.stt_meta = None
        db_session.feedback = None
        db_session.fluency_score = None
        db_session.filler_counts = None
        
        db.commit()
        
        # Start background reprocessing
        background_tasks.add_task(
            process_audio_background,
            session_id=str(session_id),
            audio_url=db_session.audio_url,
            scenario=db_session.scenario
        )
        
        logger.info("Session reprocessing started", session_id=str(session_id))
        
        return SessionStatus(status="processing", stage="stt", progress=0)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to reprocess session", error=str(e), session_id=str(session_id))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reprocess session"
        )


@router.get("/sessions/stats")
async def get_processing_stats(
    db: Session = Depends(get_database_session),
    current_user_id: str = Depends(get_current_user_id)
):
    """Get processing statistics (admin only)."""
    try:
        # Get session counts by status
        total_sessions = db.query(SessionModel).count()
        created_sessions = db.query(SessionModel).filter(SessionModel.status == "created").count()
        uploaded_sessions = db.query(SessionModel).filter(SessionModel.status == "uploaded").count()
        processing_sessions = db.query(SessionModel).filter(SessionModel.status == "processing").count()
        completed_sessions = db.query(SessionModel).filter(SessionModel.status == "done").count()
        failed_sessions = db.query(SessionModel).filter(SessionModel.status == "failed").count()
        
        # Calculate success rate
        success_rate = (completed_sessions / total_sessions * 100) if total_sessions > 0 else 0
        
        return {
            "total_sessions": total_sessions,
            "created": created_sessions,
            "uploaded": uploaded_sessions,
            "processing": processing_sessions,
            "completed": completed_sessions,
            "failed": failed_sessions,
            "success_rate": round(success_rate, 2)
        }
        
    except Exception as e:
        logger.error("Failed to get processing stats", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get processing stats"
        )


async def process_audio_background(
    session_id: str,
    audio_url: str,
    scenario: str
):
    """Background task for audio processing (reused from sessions.py)."""
    from app.core.database import SessionLocal
    
    db = SessionLocal()
    try:
        logger.info("Starting background audio processing", session_id=session_id)
        
        # Update status to processing
        db_session = db.query(SessionModel).filter(SessionModel.id == UUID(session_id)).first()
        if db_session:
            db_session.status = "processing"
            db.commit()
        
        # Process audio
        processor = AudioProcessor()
        result = await processor.process_audio(
            audio_url=audio_url,
            scenario=scenario
        )
        
        # Update session with results
        if db_session:
            db_session.stt_transcript = result["transcript"]
            db_session.stt_meta = result["stt_metadata"]
            db_session.feedback = result["llm_feedback"]
            db_session.fluency_score = result["llm_feedback"]["fluency_score"]
            db_session.filler_counts = result["deterministic_analysis"]["filler_counts"]
            db_session.status = "done"
            
            db.commit()
            
            logger.info("Background audio processing completed", 
                       session_id=session_id, 
                       fluency_score=result["llm_feedback"]["fluency_score"])
        
    except Exception as e:
        logger.error("Background audio processing failed", 
                    error=str(e), session_id=session_id)
        
        # Update status to failed
        if db_session:
            db_session.status = "failed"
            db.commit()
    
    finally:
        db.close()
