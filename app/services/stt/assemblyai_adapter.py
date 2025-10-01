"""AssemblyAI STT adapter."""

import asyncio
from typing import Dict, List, Optional

import assemblyai as aai
from assemblyai import Transcript

from app.core.config import settings
from app.core.logging import LoggerMixin
from app.services.stt.base import STTAdapter, STTResult, WordTimestamp


class AssemblyAIAdapter(STTAdapter, LoggerMixin):
    """AssemblyAI STT adapter."""
    
    def __init__(self):
        aai.settings.api_key = settings.ASSEMBLYAI_API_KEY
        self.client = aai.Transcriber()
    
    async def transcribe(
        self, 
        audio_url: str, 
        language: Optional[str] = None
    ) -> STTResult:
        """Transcribe audio from URL using AssemblyAI."""
        try:
            self.logger.info("Starting AssemblyAI transcription", audio_url=audio_url)
            
            # Configure transcription
            config = aai.TranscriptionConfig(
                language_code=language,
                word_boost=["interview", "presentation", "conversation"],
                boost_param="high"
            )
            
            # Transcribe
            transcript = await asyncio.get_event_loop().run_in_executor(
                None, 
                lambda: self.client.transcribe(audio_url, config=config)
            )
            
            # Wait for completion
            while transcript.status not in [aai.TranscriptStatus.completed, aai.TranscriptStatus.failed]:
                await asyncio.sleep(1)
                transcript = await asyncio.get_event_loop().run_in_executor(
                    None, 
                    lambda: self.client.get_transcript(transcript.id)
                )
            
            if transcript.status == aai.TranscriptStatus.failed:
                raise Exception(f"AssemblyAI transcription failed: {transcript.error}")
            
            # Extract word timestamps
            word_timestamps = []
            if transcript.words:
                for word_data in transcript.words:
                    word_timestamps.append(WordTimestamp(
                        word=word_data.text,
                        start=word_data.start / 1000.0,  # Convert to seconds
                        end=word_data.end / 1000.0,
                        confidence=word_data.confidence
                    ))
            
            result = STTResult(
                transcript=transcript.text,
                word_timestamps=word_timestamps,
                language=transcript.language_code,
                confidence=transcript.confidence,
                duration=transcript.audio_duration / 1000.0 if transcript.audio_duration else None,
                raw_metadata={
                    "id": transcript.id,
                    "status": transcript.status,
                    "language_code": transcript.language_code,
                    "confidence": transcript.confidence,
                    "audio_duration": transcript.audio_duration,
                    "words": [word.model_dump() for word in transcript.words] if transcript.words else []
                }
            )
            
            self.logger.info("AssemblyAI transcription completed", 
                           transcript_length=len(result.transcript))
            return result
            
        except Exception as e:
            self.logger.error("AssemblyAI transcription failed", 
                            error=str(e), audio_url=audio_url)
            raise
    
    async def transcribe_file(
        self, 
        file_path: str, 
        language: Optional[str] = None
    ) -> STTResult:
        """Transcribe local file using AssemblyAI."""
        # AssemblyAI requires URL, so we need to upload first
        # For now, raise NotImplementedError
        raise NotImplementedError("AssemblyAI requires audio URLs, not local files")
