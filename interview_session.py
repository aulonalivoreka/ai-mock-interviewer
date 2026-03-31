from typing import List, Dict
from llm_client import InterviewLLMClient
from config import Config


class InterviewSession:
    """Manages the state and flow of a single interview session."""
    
    def __init__(self, topic: str, difficulty: str):
        if topic not in Config.INTERVIEW_TOPICS:
            raise ValueError(f"Invalid topic. Choose from: {list(Config.INTERVIEW_TOPICS.keys())}")
        if difficulty not in Config.DIFFICULTY_LEVELS:
            raise ValueError(f"Invalid difficulty. Choose from: {Config.DIFFICULTY_LEVELS}")
        
        self.topic = topic
        self.difficulty = difficulty
        self.system_prompt = Config.INTERVIEW_TOPICS[topic]
        self.llm_client = InterviewLLMClient()
        
        # Message history for multi-turn conversation
        self.messages: List[Dict[str, str]] = []
        self.turn_count = 0
    
    def start(self) -> str:
        """
        Start a new interview session and get the opening question.
        
        Returns:
            Opening question from the interviewer
        """
        opening_question = self.llm_client.get_opening_question(
            self.topic, 
            self.difficulty, 
            self.system_prompt
        )
        self.turn_count = 1
        return opening_question
    
    def submit_answer(self, candidate_answer: str) -> str:
        """
        Submit a candidate's answer and get the next interview question/feedback.
        
        Args:
            candidate_answer: The candidate's response to the current question
        
        Returns:
            Next question or feedback from the interviewer
        """
        if self.turn_count == 0:
            raise RuntimeError("Interview not started. Call start() first.")
        
        # Add candidate's answer to message history
        self.messages.append({
            "role": "user",
            "content": candidate_answer
        })
        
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
        return interviewer_response
    
    def end_session(self) -> Dict:
        """
        End the interview session and return session data.
        
        Returns:
            Dictionary containing session summary and message history
        """
        return {
            "topic": self.topic,
            "difficulty": self.difficulty,
            "turn_count": self.turn_count,
            "messages": self.messages,
        }
    
    def get_conversation_length(self) -> int:
        """Return the number of turns in the conversation."""
        return len(self.messages)
