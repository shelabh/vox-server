"""OpenAI Whisper STT adapter."""

import asyncio
from typing import Dict, List, Optional

import openai
from openai import AsyncOpenAI

from app.core.config import settings
from app.core.logging import LoggerMixin
from app.services.stt.base import STTAdapter, STTResult, WordTimestamp


class OpenAIWhisperAdapter(STTAdapter, LoggerMixin):
    """OpenAI Whisper STT adapter."""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    
    async def transcribe(
        self, 
        audio_url: str, 
        language: Optional[str] = None
    ) -> STTResult:
        """Transcribe audio from URL using OpenAI Whisper."""
        try:
            self.logger.info("Starting OpenAI Whisper transcription", audio_url=audio_url)
            
            # Download and transcribe
            response = await self.client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_url,
                language=language,
                response_format="verbose_json",
                timestamp_granularities=["word"]
            )
            
            # Extract word timestamps
            word_timestamps = []
            if hasattr(response, 'words') and response.words:
                for word_data in response.words:
                    word_timestamps.append(WordTimestamp(
                        word=word_data.word,
                        start=word_data.start,
                        end=word_data.end,
                        confidence=getattr(word_data, 'confidence', 1.0)
                    ))
            
            result = STTResult(
                transcript=response.text,
                word_timestamps=word_timestamps,
                language=response.language,
                confidence=getattr(response, 'confidence', None),
                duration=getattr(response, 'duration', None),
                raw_metadata=response.model_dump()
            )
            
            self.logger.info("OpenAI Whisper transcription completed", 
                           transcript_length=len(result.transcript))
            return result
            
        except Exception as e:
            self.logger.error("OpenAI Whisper transcription failed", 
                            error=str(e), audio_url=audio_url)
            raise
    
    async def transcribe_file(
        self, 
        file_path: str, 
        language: Optional[str] = None
    ) -> STTResult:
        """Transcribe local file using OpenAI Whisper."""
        try:
            self.logger.info("Starting OpenAI Whisper file transcription", file_path=file_path)
            
            with open(file_path, "rb") as audio_file:
                response = await self.client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    language=language,
                    response_format="verbose_json",
                    timestamp_granularities=["word"]
                )
            
            # Extract word timestamps
            word_timestamps = []
            if hasattr(response, 'words') and response.words:
                for word_data in response.words:
                    word_timestamps.append(WordTimestamp(
                        word=word_data.word,
                        start=word_data.start,
                        end=word_data.end,
                        confidence=getattr(word_data, 'confidence', 1.0)
                    ))
            
            result = STTResult(
                transcript=response.text,
                word_timestamps=word_timestamps,
                language=response.language,
                confidence=getattr(response, 'confidence', None),
                duration=getattr(response, 'duration', None),
                raw_metadata=response.model_dump()
            )
            
            self.logger.info("OpenAI Whisper file transcription completed", 
                           transcript_length=len(result.transcript))
            return result
            
        except Exception as e:
            self.logger.error("OpenAI Whisper file transcription failed", 
                            error=str(e), file_path=file_path)
            raise
