"""Tests for audio processing pipeline."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.services.processing.audio_processor import AudioProcessor
from app.services.stt.base import STTResult, WordTimestamp
from app.services.llm.base import LLMFeedback, GrammarFeedback, VocabularyFeedback, ToneFeedback, PronunciationFeedback


class TestAudioProcessor:
    """Test audio processing pipeline."""
    
    @pytest.fixture
    def mock_stt_result(self):
        """Mock STT result."""
        return STTResult(
            transcript="Hello, this is a test transcript.",
            word_timestamps=[
                WordTimestamp(word="Hello", start=0.0, end=0.5, confidence=0.9),
                WordTimestamp(word="this", start=0.5, end=0.8, confidence=0.8),
                WordTimestamp(word="is", start=0.8, end=1.0, confidence=0.9),
                WordTimestamp(word="a", start=1.0, end=1.1, confidence=0.7),
                WordTimestamp(word="test", start=1.1, end=1.4, confidence=0.8),
                WordTimestamp(word="transcript", start=1.4, end=2.0, confidence=0.9)
            ],
            language="en",
            confidence=0.85,
            duration=2.0,
            raw_metadata={"model": "whisper-1"}
        )
    
    @pytest.fixture
    def mock_llm_feedback(self):
        """Mock LLM feedback."""
        return LLMFeedback(
            grammar=[
                GrammarFeedback(
                    issue="Missing article",
                    suggestion="Add 'the' before 'test'",
                    confidence=0.8,
                    position=4
                )
            ],
            vocabulary=[
                VocabularyFeedback(
                    word="test",
                    suggestion="examination",
                    level="intermediate",
                    definition="A formal assessment"
                )
            ],
            filler_counts={"um": 2, "uh": 1},
            tone=ToneFeedback(
                overall_tone="professional",
                suggestions=["Speak with more confidence"],
                confidence=0.7
            ),
            pronunciation=[
                PronunciationFeedback(
                    word="transcript",
                    issue="Mispronounced",
                    suggestion="TRANS-cript",
                    confidence=0.6
                )
            ],
            fluency_score=7.5
        )
    
    @pytest.fixture
    def processor(self):
        """Create audio processor with mocked adapters."""
        processor = AudioProcessor()
        
        # Mock STT adapter
        processor.stt_adapter = AsyncMock()
        processor.stt_adapter.transcribe = AsyncMock()
        
        # Mock LLM adapter
        processor.llm_adapter = AsyncMock()
        processor.llm_adapter.generate_feedback = AsyncMock()
        
        return processor
    
    @pytest.mark.asyncio
    async def test_process_audio_success(
        self, 
        processor, 
        mock_stt_result, 
        mock_llm_feedback
    ):
        """Test successful audio processing."""
        # Setup mocks
        processor.stt_adapter.transcribe.return_value = mock_stt_result
        processor.llm_adapter.generate_feedback.return_value = mock_llm_feedback
        
        # Process audio
        result = await processor.process_audio(
            audio_url="https://example.com/test.mp3",
            scenario="interview"
        )
        
        # Verify STT was called
        processor.stt_adapter.transcribe.assert_called_once()
        
        # Verify LLM was called
        processor.llm_adapter.generate_feedback.assert_called_once()
        
        # Verify result structure
        assert "transcript" in result
        assert "stt_metadata" in result
        assert "deterministic_analysis" in result
        assert "llm_feedback" in result
        
        # Verify transcript
        assert result["transcript"] == mock_stt_result.transcript
        
        # Verify STT metadata
        assert "word_timestamps" in result["stt_metadata"]
        assert len(result["stt_metadata"]["word_timestamps"]) == 6
        
        # Verify deterministic analysis
        assert "filler_counts" in result["deterministic_analysis"]
        assert "low_confidence_words" in result["deterministic_analysis"]
        
        # Verify LLM feedback
        assert result["llm_feedback"]["fluency_score"] == 7.5
        assert len(result["llm_feedback"]["grammar"]) == 1
        assert len(result["llm_feedback"]["vocabulary"]) == 1
    
    def test_analyze_deterministic(self, processor, mock_stt_result):
        """Test deterministic analysis."""
        result = processor._analyze_deterministic(mock_stt_result)
        
        # Verify structure
        assert "filler_counts" in result
        assert "low_confidence_words" in result
        assert "total_words" in result
        assert "average_confidence" in result
        
        # Verify counts
        assert result["total_words"] == 6
        assert result["average_confidence"] > 0.8
        
        # Verify low confidence words (word with confidence < 0.6)
        low_conf_words = result["low_confidence_words"]
        assert len(low_conf_words) == 1  # "a" has confidence 0.7, but let's check
        assert low_conf_words[0]["word"] == "a"
        assert low_conf_words[0]["confidence"] == 0.7
    
    def test_filler_word_detection(self, processor):
        """Test filler word detection."""
        # Create STT result with filler words
        transcript_with_fillers = "Hello um this is uh a test like you know"
        stt_result = STTResult(
            transcript=transcript_with_fillers,
            word_timestamps=[
                WordTimestamp(word="Hello", start=0.0, end=0.5, confidence=0.9),
                WordTimestamp(word="um", start=0.5, end=0.7, confidence=0.8),
                WordTimestamp(word="this", start=0.7, end=1.0, confidence=0.8),
                WordTimestamp(word="is", start=1.0, end=1.2, confidence=0.9),
                WordTimestamp(word="uh", start=1.2, end=1.4, confidence=0.8),
                WordTimestamp(word="a", start=1.4, end=1.5, confidence=0.7),
                WordTimestamp(word="test", start=1.5, end=1.8, confidence=0.8),
                WordTimestamp(word="like", start=1.8, end=2.0, confidence=0.8),
                WordTimestamp(word="you", start=2.0, end=2.1, confidence=0.8),
                WordTimestamp(word="know", start=2.1, end=2.3, confidence=0.8)
            ],
            language="en",
            confidence=0.85,
            duration=2.3
        )
        
        result = processor._analyze_deterministic(stt_result)
        
        # Verify filler counts
        filler_counts = result["filler_counts"]
        assert filler_counts["um"] == 1
        assert filler_counts["uh"] == 1
        assert filler_counts["like"] == 1
        assert filler_counts["you know"] == 1
