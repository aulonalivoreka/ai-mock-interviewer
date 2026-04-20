from typing import List, Dict
from llm_client import InterviewLLMClient
from config import Config
from utils import validate_non_empty, APIException
from logger import get_logger
from database import InterviewDatabase

logger = get_logger()


class InterviewSession:
    """Manages the state and flow of a single interview session."""
    
    def __init__(self, topic: str, difficulty: str, save_to_db: bool = True):
        if topic not in Config.INTERVIEW_TOPICS:
            raise ValueError(
                f"Invalid topic '{topic}'. Choose from: {', '.join(Config.INTERVIEW_TOPICS.keys())}"
            )
        if difficulty not in Config.DIFFICULTY_LEVELS:
            raise ValueError(
                f"Invalid difficulty '{difficulty}'. Choose from: {', '.join(Config.DIFFICULTY_LEVELS)}"
            )
        
        self.topic = topic
        self.difficulty = difficulty
        self.system_prompt = Config.INTERVIEW_TOPICS[topic]
        self.save_to_db = save_to_db
        
        try:
            self.llm_client = InterviewLLMClient()
        except APIException as e:
            logger.error(f"Failed to initialize LLM client: {str(e)}")
            raise
        
        self.db = InterviewDatabase() if save_to_db else None
        
        # Message history for multi-turn conversation
        self.messages: List[Dict[str, str]] = []
        self.turn_count = 0
        logger.info(f"Interview session created: {difficulty} {topic}")
    
    def start(self) -> str:
        """
        Start a new interview session and get the opening question.
        
        Returns:
            Opening question from the interviewer
        
        Raises:
            APIException: If API call fails after retries
        """
        try:
            opening_question = self.llm_client.get_opening_question(
                self.topic, 
                self.difficulty, 
                self.system_prompt
            )
            self.messages.append({
                "role": "assistant",
                "content": opening_question,
            })
            self.turn_count = 1
            logger.info("Interview started")
            return opening_question
        except Exception as e:
            logger.error(f"Failed to get opening question: {str(e)}")
            raise
    
    def submit_answer(self, candidate_answer: str) -> str:
        """
        Submit a candidate's answer and get the next interview question/feedback.
        
        Args:
            candidate_answer: The candidate's response to the current question
        
        Returns:
            Next question or feedback from the interviewer
        
        Raises:
            RuntimeError: If interview hasn't been started
            ValueError: If answer is empty
            APIException: If API call fails after retries
        """
        if self.turn_count == 0:
            raise RuntimeError("Interview not started. Call start() first.")
        
        # Validate answer
        try:
            candidate_answer = validate_non_empty(candidate_answer, "Answer")
        except ValueError as e:
            logger.warning(f"Invalid answer submission: {str(e)}")
            raise
        
        # Add candidate's answer to message history
        self.messages.append({
            "role": "user",
            "content": candidate_answer
        })
        
        try:
            # Get interviewer's response
            interviewer_response = self.llm_client.get_interviewer_response(
                self.system_prompt,
                self.messages
            )
            
            # Add interviewer's response to message history
            self.messages.append({
                "role": "assistant",
                "content": interviewer_response
            })
            
            self.turn_count += 1
            logger.debug(f"Turn {self.turn_count}: Answer received and response generated")
            return interviewer_response
        except Exception as e:
            logger.error(f"Failed to get interviewer response: {str(e)}")
            # Remove the last user message since we couldn't get a response
            if self.messages and self.messages[-1]["role"] == "user":
                self.messages.pop()
            raise
    
    def end_session(self) -> Dict:
        """
        End the interview session and return session data.
        Optionally saves to database if enabled.

        Returns:
            Dictionary containing session summary and message history
        """
        feedback = self.llm_client._default_feedback()
        try:
            feedback = self.llm_client.generate_structured_feedback(
                messages=self.messages,
                topic=self.topic,
                difficulty=self.difficulty,
            )
        except Exception as e:
            logger.warning(f"Failed to generate structured feedback: {str(e)}")

        session_data = {
            "topic": self.topic,
            "difficulty": self.difficulty,
            "turn_count": self.turn_count,
            "messages": self.messages,
            "feedback": feedback,
        }
        
        # Save to database if enabled
        if self.save_to_db and self.db:
            try:
                session_id = self.db.save_session(
                    topic=self.topic,
                    difficulty=self.difficulty,
                    messages=self.messages,
                    feedback=feedback,
                )
                session_data["session_id"] = session_id
                logger.info(f"Session saved to database with ID: {session_id}")
            except Exception as e:
                logger.error(f"Failed to save session to database: {str(e)}")
        
    def get_conversation_length(self) -> int:
        """Return the number of turns in the conversation."""
        return len(self.messages)
