"""User schemas."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr


class UserBase(BaseModel):
    """Base user schema."""
    name: Optional[str] = None
    email: Optional[EmailStr] = None


class UserCreate(UserBase):
    """User creation schema."""
    email: EmailStr
    name: str


class UserUpdate(UserBase):
    """User update schema."""
    pass


class User(UserBase):
    """User response schema."""
    id: UUID
    created_at: datetime
    
    class Config:
        from_attributes = True
