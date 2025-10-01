"""AWS S3 storage service."""

import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional

import boto3
from botocore.exceptions import ClientError

from app.core.config import settings
from app.core.logging import LoggerMixin


class S3Service(LoggerMixin):
    """AWS S3 storage service for audio files."""
    
    def __init__(self):
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION
        )
        self.bucket_name = settings.S3_BUCKET_NAME
    
    async def generate_presigned_upload_url(
        self, 
        session_id: str, 
        file_extension: str = "mp3",
        expires_in: int = 3600
    ) -> Dict[str, str]:
        """
        Generate presigned URL for audio upload.
        
        Args:
            session_id: Unique session identifier
            file_extension: Audio file extension
            expires_in: URL expiration time in seconds
            
        Returns:
            Dictionary with upload URL and headers
        """
        try:
            # Generate unique object key
            object_key = f"sessions/{session_id}/audio.{file_extension}"
            
            # Generate presigned URL
            presigned_url = self.s3_client.generate_presigned_url(
                'put_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': object_key,
                    'ContentType': f'audio/{file_extension}',
                    'ContentLengthRange': (1, settings.MAX_AUDIO_SIZE_MB * 1024 * 1024)
                },
                ExpiresIn=expires_in
            )
            
            self.logger.info("Generated presigned upload URL", 
                           session_id=session_id, object_key=object_key)
            
            return {
                "upload_url": presigned_url,
                "method": "PUT",
                "headers": {
                    "Content-Type": f"audio/{file_extension}"
                }
            }
            
        except ClientError as e:
            self.logger.error("Failed to generate presigned URL", 
                            error=str(e), session_id=session_id)
            raise
    
    async def get_audio_url(self, session_id: str, file_extension: str = "mp3") -> str:
        """
        Get public URL for uploaded audio file.
        
        Args:
            session_id: Session identifier
            file_extension: Audio file extension
            
        Returns:
            Public URL to the audio file
        """
        object_key = f"sessions/{session_id}/audio.{file_extension}"
        return f"https://{self.bucket_name}.s3.{settings.AWS_REGION}.amazonaws.com/{object_key}"
    
    async def delete_audio_file(self, session_id: str, file_extension: str = "mp3") -> bool:
        """
        Delete audio file from S3.
        
        Args:
            session_id: Session identifier
            file_extension: Audio file extension
            
        Returns:
            True if successful, False otherwise
        """
        try:
            object_key = f"sessions/{session_id}/audio.{file_extension}"
            
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=object_key
            )
            
            self.logger.info("Deleted audio file", session_id=session_id, object_key=object_key)
            return True
            
        except ClientError as e:
            self.logger.error("Failed to delete audio file", 
                            error=str(e), session_id=session_id)
            return False
    
    async def set_lifecycle_policy(self, days: int = None) -> bool:
        """
        Set lifecycle policy for audio files.
        
        Args:
            days: Number of days before deletion (default from settings)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            days = days or settings.AUDIO_RETENTION_DAYS
            
            lifecycle_config = {
                'Rules': [
                    {
                        'ID': 'AudioRetentionPolicy',
                        'Status': 'Enabled',
                        'Filter': {
                            'Prefix': 'sessions/'
                        },
                        'Expiration': {
                            'Days': days
                        }
                    }
                ]
            }
            
            self.s3_client.put_bucket_lifecycle_configuration(
                Bucket=self.bucket_name,
                LifecycleConfiguration=lifecycle_config
            )
            
            self.logger.info("Set S3 lifecycle policy", days=days)
            return True
            
        except ClientError as e:
            self.logger.error("Failed to set lifecycle policy", error=str(e))
            return False
