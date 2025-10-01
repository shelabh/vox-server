"""Session API endpoints."""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user_id, get_database_session
from app.core.logging import get_logger
from app.models.session import Session as SessionModel
from app.schemas.session import (
    Session as SessionSchema,
    SessionCreate,
    SessionComplete,
    SessionStatus,
    PresignedUploadResponse,
    SessionList
)
from app.services.processing.audio_processor import AudioProcessor
from app.services.storage.s3_service import S3Service

router = APIRouter(prefix="/api/sessions", tags=["sessions"])
logger = get_logger(__name__)


@router.post("/", response_model=SessionSchema, status_code=status.HTTP_201_CREATED)
async def create_session(
    session_data: SessionCreate,
    db: Session = Depends(get_database_session),
    current_user_id: Optional[str] = Depends(get_current_user_id)
):
    """Create a new session."""
    try:
        logger.info("Creating new session", scenario=session_data.scenario)
        
        # Create session in database
        db_session = SessionModel(
            user_id=UUID(current_user_id) if current_user_id else None,
            scenario=session_data.scenario
        )
        
        db.add(db_session)
        db.commit()
        db.refresh(db_session)
        
        logger.info("Session created successfully", session_id=str(db_session.id))
        
        return SessionSchema.from_orm(db_session)
        
    except Exception as e:
        logger.error("Failed to create session", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create session"
        )


@router.post("/{session_id}/presign", response_model=PresignedUploadResponse)
async def get_presigned_upload_url(
    session_id: UUID,
    file_extension: str = "mp3"
):
    """Get presigned URL for audio upload."""
    try:
        logger.info("Generating presigned upload URL", session_id=str(session_id))
        
        s3_service = S3Service()
        upload_info = await s3_service.generate_presigned_upload_url(
            session_id=str(session_id),
            file_extension=file_extension
        )
        
        logger.info("Presigned URL generated", session_id=str(session_id))
        return PresignedUploadResponse(**upload_info)
        
    except Exception as e:
        logger.error("Failed to generate presigned URL", error=str(e), session_id=str(session_id))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate upload URL"
        )


@router.post("/{session_id}/complete", response_model=SessionStatus)
async def complete_upload(
    session_id: UUID,
    completion_data: SessionComplete,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_database_session)
):
    """Notify that audio upload is complete and start processing."""
    try:
        logger.info("Starting session completion", session_id=str(session_id))
        
        # Get session from database
        db_session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if not db_session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        # Update session with audio info
        db_session.audio_url = completion_data.audio_url
        db_session.audio_duration_seconds = completion_data.duration_seconds
        db_session.status = "uploaded"
        
        db.commit()
        
        # Start background processing
        background_tasks.add_task(
            process_audio_background,
            session_id=str(session_id),
            audio_url=completion_data.audio_url,
            scenario=db_session.scenario
        )
        
        logger.info("Session upload completed, processing started", session_id=str(session_id))
        
        return SessionStatus(status="processing", stage="stt", progress=0)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to complete session upload", error=str(e), session_id=str(session_id))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to complete upload"
        )


@router.get("/{session_id}/status", response_model=SessionStatus)
async def get_session_status(
    session_id: UUID,
    db: Session = Depends(get_database_session)
):
    """Get session processing status."""
    try:
        db_session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if not db_session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        # Determine progress based on status
        progress = 0
        stage = None
        
        if db_session.status == "uploaded":
            progress = 10
            stage = "stt"
        elif db_session.status == "processing":
            if db_session.stt_transcript:
                progress = 50
                stage = "llm"
            else:
                progress = 25
                stage = "stt"
        elif db_session.status == "done":
            progress = 100
            stage = "complete"
        elif db_session.status == "failed":
            progress = 0
            stage = "error"
        
        return SessionStatus(
            status=db_session.status,
            stage=stage,
            progress=progress
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get session status", error=str(e), session_id=str(session_id))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get session status"
        )


@router.get("/{session_id}", response_model=SessionSchema)
async def get_session(
    session_id: UUID,
    db: Session = Depends(get_database_session)
):
    """Get session details and results."""
    try:
        db_session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if not db_session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        return SessionSchema.from_orm(db_session)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get session", error=str(e), session_id=str(session_id))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get session"
        )


@router.get("/", response_model=SessionList)
async def list_sessions(
    user_id: Optional[UUID] = Query(None),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_database_session)
):
    """Get paginated list of sessions."""
    try:
        query = db.query(SessionModel)
        
        if user_id:
            query = query.filter(SessionModel.user_id == user_id)
        
        # Get total count
        total = query.count()
        
        # Get paginated results
        sessions = query.offset(offset).limit(limit).all()
        
        return SessionList(
            sessions=[SessionSchema.from_orm(session) for session in sessions],
            total=total,
            limit=limit,
            offset=offset
        )
        
    except Exception as e:
        logger.error("Failed to list sessions", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list sessions"
        )


async def process_audio_background(
    session_id: str,
    audio_url: str,
    scenario: str
):
    """Background task for audio processing."""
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
