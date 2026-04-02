import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    INTERVIEW_MODEL = os.getenv("INTERVIEW_MODEL", "gpt-4-turbo-preview")
    INTERVIEW_TEMPERATURE = float(os.getenv("INTERVIEW_TEMPERATURE", "0.7"))
    MAX_CONVERSATION_TURNS = 20
    
    # Interview topics and their system prompts
    INTERVIEW_TOPICS = {
        "system_design": "You are an expert technical interviewer specializing in system design interviews at top tech companies. Your role is to ask progressively harder questions about designing scalable systems. Keep your responses concise (1-2 paragraphs). Challenge assumptions and probe for depth.",
        "algorithms": "You are an expert technical interviewer specializing in algorithms and data structures. Ask questions that test understanding of time/space complexity, optimization techniques, and problem-solving approaches. Keep responses concise (1-2 paragraphs).",
        "behavioral": "You are an expert behavioral interviewer. Ask questions about past experiences, decision-making, teamwork, and conflict resolution. Use the STAR method (Situation, Task, Action, Result) to evaluate responses. Keep responses concise (1-2 paragraphs).",
        "databases": "You are an expert technical interviewer specializing in database design and SQL. Ask questions about schema design, indexing, optimization, and trade-offs. Keep responses concise (1-2 paragraphs).",
    }
    
    DIFFICULTY_LEVELS = ["junior", "mid", "senior"]
    
    # Retry configuration
    RETRY_MAX_ATTEMPTS = 3
    RETRY_INITIAL_WAIT = 1.0  # seconds
    RETRY_BACKOFF_FACTOR = 2.0
    RETRY_MAX_WAIT = 60.0  # seconds
    RETRY_JITTER = True
    
    # API timeout
    API_TIMEOUT = 30.0  # seconds
