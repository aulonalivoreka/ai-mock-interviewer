from openai import OpenAI
from config import Config


class InterviewLLMClient:
    """Manages LLM API interactions for the interview."""
    
    def __init__(self):
        self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
        self.model = Config.INTERVIEW_MODEL
        self.temperature = Config.INTERVIEW_TEMPERATURE
    
    def get_interviewer_response(self, system_prompt: str, messages: list) -> str:
        """
        Get response from LLM interviewer.
        
        Args:
            system_prompt: System message defining the interviewer's role
            messages: List of message dicts with 'role' and 'content' keys
        
        Returns:
            String response from the interviewer
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                temperature=self.temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    *messages
                ],
                max_tokens=500,
            )
            return response.choices[0].message.content
        except Exception as e:
            raise Exception(f"LLM API error: {str(e)}")
    
    def get_opening_question(self, topic: str, difficulty: str, system_prompt: str) -> str:
        """
        Get the opening interview question for a topic and difficulty.
        
        Args:
            topic: Interview topic
            difficulty: Difficulty level (junior, mid, senior)
            system_prompt: System message defining the interviewer's role
        
        Returns:
            Opening question from the interviewer
        """
        prompt = (
            f"Generate a single, clear opening question for a {difficulty}-level "
            f"{topic} interview. Make it specific and thought-provoking. "
            f"Do not include any preamble, just the question."
        )
        
        messages = [
            {"role": "user", "content": prompt}
        ]
        
        return self.get_interviewer_response(system_prompt, messages)
