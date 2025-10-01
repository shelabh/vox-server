"""Application configuration settings."""

import os
from typing import List, Optional
from pydantic import BaseModel, validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""
    
    # Application
    APP_NAME: str = "VOX Backend"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"
    
    # Database
    DATABASE_URL: str = "postgresql://vox_user:vox_password@localhost:5432/vox_db"
    DATABASE_URL_ASYNC: str = "postgresql+asyncpg://vox_user:vox_password@localhost:5432/vox_db"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # AWS S3
    AWS_ACCESS_KEY_ID: str = "your_access_key"
    AWS_SECRET_ACCESS_KEY: str = "your_secret_key"
    AWS_REGION: str = "us-east-1"
    S3_BUCKET_NAME: str = "vox-audio-storage"
    
    # API Keys
    OPENAI_API_KEY: Optional[str] = None
    ASSEMBLYAI_API_KEY: Optional[str] = None
    
    # JWT
    JWT_SECRET_KEY: str = "your_jwt_secret_key_here_change_in_production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Security
    SECRET_KEY: str = "your_secret_key_here_change_in_production"
    ALLOWED_HOSTS: List[str] = ["localhost", "127.0.0.1"]
    
    # Monitoring
    SENTRY_DSN: Optional[str] = None
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_BURST: int = 10
    
    # Audio Processing
    MAX_AUDIO_SIZE_MB: int = 30
    AUDIO_RETENTION_DAYS: int = 90
    
    # Provider Settings
    DEFAULT_LLM_PROVIDER: str = "openai"
    DEFAULT_STT_PROVIDER: str = "openai"
    
    @validator("ALLOWED_HOSTS", pre=True)
    def parse_allowed_hosts(cls, v):
        if isinstance(v, str):
            return [host.strip() for host in v.split(",")]
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()
