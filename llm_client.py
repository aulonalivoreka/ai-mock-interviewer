import json

from openai import OpenAI, RateLimitError, APIError, APIConnectionError, APITimeoutError
from config import Config
from utils import (
    retry_with_backoff,
    validate_non_empty,
    truncate_message_history,
    RateLimitException,
    TimeoutException,
    APIException,
)
from logger import get_logger

logger = get_logger()


class InterviewLLMClient:
    """Manages LLM API interactions for the interview."""
    
    def __init__(self):
        if not Config.OPENAI_API_KEY:
            raise APIException(
                "OPENAI_API_KEY not found. Please set it in your .env file."
            )
        self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
        self.model = Config.INTERVIEW_MODEL
        self.temperature = Config.INTERVIEW_TEMPERATURE
        logger.info(f"LLM Client initialized with model: {self.model}")
    
    @retry_with_backoff(
        max_attempts=3,
        initial_wait=1.0,
        backoff_factor=2.0,
        max_wait=60.0,
        jitter=True,
        retriable_exceptions=(RateLimitError, APIConnectionError, APITimeoutError),
    )
    def _call_api(self, messages: list) -> str:
        """
        Internal method to call the OpenAI API with retry logic.
        
        Args:
            messages: List of message dicts with 'role' and 'content' keys
        
        Returns:
            String response from the API
        
        Raises:
            RateLimitException: On rate limit error
            TimeoutException: On timeout error
            APIException: On other API errors
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                temperature=self.temperature,
                messages=messages,
                max_tokens=500,
                timeout=Config.API_TIMEOUT,
            )
            return response.choices[0].message.content
        except RateLimitError as e:
            logger.error(f"Rate limit exceeded: {str(e)}")
            raise RateLimitException(f"API rate limit exceeded. Please try again in a moment.")
        except APITimeoutError as e:
            logger.error(f"API timeout: {str(e)}")
            raise TimeoutException(f"API request timed out. Please check your connection and try again.")
        except APIConnectionError as e:
            logger.error(f"API connection error: {str(e)}")
            raise RateLimitException(f"Connection error. Please check your internet and try again.")
        except APIError as e:
            logger.error(f"API error: {str(e)}")
            raise APIException(f"API error: {str(e)}")
    
    def get_interviewer_response(self, system_prompt: str, messages: list) -> str:
        """
        Get response from LLM interviewer with error handling.
        
        Args:
            system_prompt: System message defining the interviewer's role
            messages: List of message dicts with 'role' and 'content' keys
        
        Returns:
            String response from the interviewer
        
        Raises:
            RateLimitException: On rate limit error
            TimeoutException: On timeout error
            APIException: On other API errors
        """
        # Validate inputs
        validate_non_empty(system_prompt, "System prompt")
        if not messages:
            raise ValueError("Messages list cannot be empty")
        
        # Truncate history if needed to avoid token limits
        truncated_messages = truncate_message_history(messages, max_tokens=8000)
        
        full_messages = [
            {"role": "system", "content": system_prompt},
            *truncated_messages
        ]
        
        logger.debug(f"Calling API with {len(full_messages)} messages")
        return self._call_api(full_messages)
    
    def get_opening_question(self, topic: str, difficulty: str, system_prompt: str) -> str:
        """
        Get the opening interview question for a topic and difficulty.
        
        Args:
            topic: Interview topic
            difficulty: Difficulty level (junior, mid, senior)
            system_prompt: System message defining the interviewer's role
        
        Returns:
            Opening question from the interviewer
        
        Raises:
            RateLimitException: On rate limit error
            TimeoutException: On timeout error
            APIException: On other API errors
        """
        prompt = (
            f"Generate a single, clear opening question for a {difficulty}-level "
            f"{topic} interview. Make it specific and thought-provoking. "
            f"Do not include any preamble, just the question."
        )
        
        messages = [
            {"role": "user", "content": prompt}
        ]
        
        logger.debug(f"Generating opening question for {topic} at {difficulty} level")
        return self.get_interviewer_response(system_prompt, messages)

    @staticmethod
    def _default_feedback(reason: str = "Not enough interview data to generate feedback.") -> dict:
        """Return a safe default feedback payload."""
        return {
            "overall_score": 0,
            "scores": {
                "clarity": 0,
                "technical_depth": 0,
                "communication": 0,
                "problem_solving": 0,
            },
            "strengths": [],
            "improvement_areas": [],
            "summary": reason,
            "next_steps": [],
        }

    @staticmethod
    def _extract_json_payload(raw_text: str) -> dict:
        """Extract and parse JSON from a model response."""
        try:
            return json.loads(raw_text)
        except json.JSONDecodeError:
            pass

        start = raw_text.find("{")
        end = raw_text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise APIException("Unable to parse feedback JSON from model response.")

        try:
            return json.loads(raw_text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise APIException("Invalid feedback JSON format returned by model.") from exc

    def generate_structured_feedback(self, messages: list, topic: str, difficulty: str) -> dict:
        """
        Generate structured end-of-session feedback in JSON format.

        Args:
            messages: Full interview message history
            topic: Interview topic
            difficulty: Interview difficulty

        Returns:
            Dictionary containing structured feedback
        """
        if len(messages) < 2:
            return self._default_feedback()

        transcript_lines = []
        for msg in messages:
            role = "Candidate" if msg.get("role") == "user" else "Interviewer"
            transcript_lines.append(f"{role}: {msg.get('content', '').strip()}")
        transcript = "\n\n".join(transcript_lines)

        feedback_system_prompt = (
            "You are an expert technical interview evaluator. "
            "Return only valid JSON with no markdown, no extra text."
        )

        feedback_request = (
            f"Evaluate this mock interview transcript. Topic: {topic}. Difficulty: {difficulty}.\n\n"
            "Return JSON with exactly this schema:\n"
            "{\n"
            "  \"overall_score\": integer 1-10,\n"
            "  \"scores\": {\n"
            "    \"clarity\": integer 1-10,\n"
            "    \"technical_depth\": integer 1-10,\n"
            "    \"communication\": integer 1-10,\n"
            "    \"problem_solving\": integer 1-10\n"
            "  },\n"
            "  \"strengths\": string[],\n"
            "  \"improvement_areas\": string[],\n"
            "  \"summary\": string,\n"
            "  \"next_steps\": string[]\n"
            "}\n\n"
            "Interview transcript:\n"
            f"{transcript}"
        )

        full_messages = [
            {"role": "system", "content": feedback_system_prompt},
            {"role": "user", "content": feedback_request},
        ]

        logger.info("Generating structured interview feedback")
        raw_feedback = self._call_api(full_messages)
        parsed_feedback = self._extract_json_payload(raw_feedback)

        # Ensure all expected fields exist, even if model omits some.
        default = self._default_feedback()
        parsed_feedback.setdefault("overall_score", default["overall_score"])
        parsed_feedback.setdefault("scores", default["scores"])
        parsed_feedback.setdefault("strengths", default["strengths"])
        parsed_feedback.setdefault("improvement_areas", default["improvement_areas"])
        parsed_feedback.setdefault("summary", default["summary"])
        parsed_feedback.setdefault("next_steps", default["next_steps"])

        return parsed_feedback
