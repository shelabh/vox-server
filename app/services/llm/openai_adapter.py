"""OpenAI GPT LLM adapter."""

import json
from typing import Dict, List, Optional

import openai
from openai import AsyncOpenAI

from app.core.config import settings
from app.core.logging import LoggerMixin
from app.services.llm.base import (
    LLMAdapter,
    LLMFeedback,
    GrammarFeedback,
    VocabularyFeedback,
    PronunciationFeedback,
    ToneFeedback
)


class OpenAIGPTAdapter(LLMAdapter, LoggerMixin):
    """OpenAI GPT LLM adapter for feedback generation."""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = "gpt-4"
    
    async def generate_feedback(
        self,
        transcript: str,
        stt_metadata: Optional[Dict] = None,
        scenario: str = "general"
    ) -> LLMFeedback:
        """Generate structured feedback using OpenAI GPT."""
        try:
            self.logger.info("Starting OpenAI GPT feedback generation", 
                           transcript_length=len(transcript), scenario=scenario)
            
            # Create system prompt
            system_prompt = self._create_system_prompt(scenario)
            
            # Create user prompt with transcript and metadata
            user_prompt = self._create_user_prompt(transcript, stt_metadata)
            
            # Call OpenAI API
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
                max_tokens=2000
            )
            
            # Parse JSON response
            feedback_text = response.choices[0].message.content
            feedback_data = json.loads(feedback_text)
            
            # Convert to LLMFeedback object
            feedback = LLMFeedback(
                grammar=[
                    GrammarFeedback(**item) for item in feedback_data.get("grammar", [])
                ],
                vocabulary=[
                    VocabularyFeedback(**item) for item in feedback_data.get("vocabulary", [])
                ],
                filler_counts=feedback_data.get("filler_counts", {}),
                tone=ToneFeedback(**feedback_data.get("tone", {})),
                pronunciation=[
                    PronunciationFeedback(**item) for item in feedback_data.get("pronunciation", [])
                ],
                fluency_score=feedback_data.get("fluency_score", 0.0)
            )
            
            self.logger.info("OpenAI GPT feedback generation completed", 
                           fluency_score=feedback.fluency_score)
            return feedback
            
        except json.JSONDecodeError as e:
            self.logger.error("Failed to parse OpenAI response as JSON", error=str(e))
            raise ValueError("Invalid JSON response from OpenAI")
        except Exception as e:
            self.logger.error("OpenAI GPT feedback generation failed", error=str(e))
            raise
    
    def _create_system_prompt(self, scenario: str) -> str:
        """Create system prompt for feedback generation."""
        return f"""You are an expert English communication coach analyzing a {scenario} practice session. 

Your task is to provide structured feedback in the following JSON format:

{{
    "grammar": [
        {{
            "issue": "specific grammar issue found",
            "suggestion": "how to fix it",
            "confidence": 0.0-1.0,
            "position": optional_word_position
        }}
    ],
    "vocabulary": [
        {{
            "word": "word that could be improved",
            "suggestion": "better alternative",
            "level": "beginner/intermediate/advanced",
            "definition": "brief definition"
        }}
    ],
    "filler_counts": {{
        "uh": count,
        "um": count,
        "like": count,
        "you know": count,
        "so": count,
        "actually": count
    }},
    "tone": {{
        "overall_tone": "professional/casual/confident/nervous",
        "suggestions": ["specific tone improvements"],
        "confidence": 0.0-1.0
    }},
    "pronunciation": [
        {{
            "word": "mispronounced word",
            "issue": "what's wrong",
            "suggestion": "how to say it correctly",
            "confidence": 0.0-1.0
        }}
    ],
    "fluency_score": 0.0-10.0
}}

Focus on:
- Grammar errors and improvements
- Vocabulary enhancement opportunities
- Filler word usage
- Overall tone and confidence
- Pronunciation issues
- Overall fluency (0-10 scale)

Be constructive and specific. Only include issues that are actually present in the transcript."""

    def _create_user_prompt(self, transcript: str, stt_metadata: Optional[Dict] = None) -> str:
        """Create user prompt with transcript and metadata."""
        prompt = f"Please analyze this transcript:\n\n{transcript}\n\n"
        
        if stt_metadata:
            prompt += f"STT Metadata:\n{json.dumps(stt_metadata, indent=2)}\n\n"
        
        prompt += "Provide your analysis in the exact JSON format specified in the system prompt."
        
        return prompt
