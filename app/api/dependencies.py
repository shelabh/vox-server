"""API dependencies for authentication and database access."""

from typing import Generator

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import verify_token


def get_current_user_id(token: str = None) -> str:
    """Get current user ID from JWT token."""
    if not token:
        return None
    
    user_id = verify_token(token)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user_id


def get_database_session() -> Generator[Session, None, None]:
    """Get database session dependency."""
    return get_db()
