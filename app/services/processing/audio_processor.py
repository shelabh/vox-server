"""Audio processing pipeline service."""

import re
from typing import Dict, List, Optional

from app.core.logging import LoggerMixin
from app.services.llm.factory import create_llm_adapter
from app.services.stt.factory import create_stt_adapter


class AudioProcessor(LoggerMixin):
    """Main audio processing pipeline."""
    
    def __init__(self, stt_provider: str = "openai", llm_provider: str = "openai"):
        self.stt_adapter = create_stt_adapter(stt_provider)
        self.llm_adapter = create_llm_adapter(llm_provider)
        
        # Filler words to detect
        self.filler_words = [
            "uh", "um", "like", "you know", "so", "actually", 
            "well", "basically", "literally", "totally"
        ]
    
    async def process_audio(
        self,
        audio_url: str,
        scenario: str = "general",
        language: Optional[str] = None
    ) -> Dict:
        """
        Process audio through the complete pipeline.
        
        Args:
            audio_url: URL to the audio file
            scenario: Practice scenario
            language: Optional language hint
            
        Returns:
            Dictionary with processing results
        """
        try:
            self.logger.info("Starting audio processing", 
                           audio_url=audio_url, scenario=scenario)
            
            # Step 1: Speech-to-Text
            self.logger.info("Step 1: Speech-to-Text processing")
            stt_result = await self.stt_adapter.transcribe(audio_url, language)
            
            # Step 2: Deterministic analysis
            self.logger.info("Step 2: Deterministic analysis")
            deterministic_analysis = self._analyze_deterministic(stt_result)
            
            # Step 3: LLM feedback generation
            self.logger.info("Step 3: LLM feedback generation")
            llm_feedback = await self.llm_adapter.generate_feedback(
                transcript=stt_result.transcript,
                stt_metadata=stt_result.raw_metadata,
                scenario=scenario
            )
            
            # Step 4: Combine results
            result = {
                "transcript": stt_result.transcript,
                "stt_metadata": {
                    "word_timestamps": [
                        {
                            "word": wt.word,
                            "start": wt.start,
                            "end": wt.end,
                            "confidence": wt.confidence
                        }
                        for wt in stt_result.word_timestamps
                    ],
                    "language": stt_result.language,
                    "confidence": stt_result.confidence,
                    "duration": stt_result.duration,
                    "raw_metadata": stt_result.raw_metadata
                },
                "deterministic_analysis": deterministic_analysis,
                "llm_feedback": {
                    "grammar": [
                        {
                            "issue": g.issue,
                            "suggestion": g.suggestion,
                            "confidence": g.confidence,
                            "position": g.position
                        }
                        for g in llm_feedback.grammar
                    ],
                    "vocabulary": [
                        {
                            "word": v.word,
                            "suggestion": v.suggestion,
                            "level": v.level,
                            "definition": v.definition
                        }
                        for v in llm_feedback.vocabulary
                    ],
                    "filler_counts": llm_feedback.filler_counts,
                    "tone": {
                        "overall_tone": llm_feedback.tone.overall_tone,
                        "suggestions": llm_feedback.tone.suggestions,
                        "confidence": llm_feedback.tone.confidence
                    },
                    "pronunciation": [
                        {
                            "word": p.word,
                            "issue": p.issue,
                            "suggestion": p.suggestion,
                            "confidence": p.confidence
                        }
                        for p in llm_feedback.pronunciation
                    ],
                    "fluency_score": llm_feedback.fluency_score
                }
            }
            
            self.logger.info("Audio processing completed successfully", 
                           transcript_length=len(stt_result.transcript),
                           fluency_score=llm_feedback.fluency_score)
            
            return result
            
        except Exception as e:
            self.logger.error("Audio processing failed", error=str(e), audio_url=audio_url)
            raise
    
    def _analyze_deterministic(self, stt_result) -> Dict:
        """Perform deterministic analysis on STT results."""
        transcript = stt_result.transcript.lower()
        
        # Count filler words
        filler_counts = {}
        for filler in self.filler_words:
            # Use word boundaries to avoid partial matches
            pattern = r'\b' + re.escape(filler) + r'\b'
            count = len(re.findall(pattern, transcript))
            if count > 0:
                filler_counts[filler] = count
        
        # Identify low-confidence words
        low_confidence_words = []
        if stt_result.word_timestamps:
            for word_data in stt_result.word_timestamps:
                if word_data.confidence < 0.6:
                    low_confidence_words.append({
                        "word": word_data.word,
                        "confidence": word_data.confidence,
                        "start": word_data.start,
                        "end": word_data.end
                    })
        
        return {
            "filler_counts": filler_counts,
            "low_confidence_words": low_confidence_words,
            "total_words": len(stt_result.word_timestamps) if stt_result.word_timestamps else 0,
            "average_confidence": (
                sum(wt.confidence for wt in stt_result.word_timestamps) / len(stt_result.word_timestamps)
                if stt_result.word_timestamps else 0.0
            )
        }
