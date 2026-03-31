#!/usr/bin/env python3
"""
CLI interface for the AI Mock Interviewer.
Run: python cli.py
"""

import sys
from interview_session import InterviewSession
from config import Config


def print_header(text: str):
    """Print a formatted header."""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60 + "\n")


def print_section(text: str):
    """Print a section divider."""
    print("\n" + "-" * 60)
    print(f"  {text}")
    print("-" * 60 + "\n")


def select_topic() -> str:
    """Let user select an interview topic."""
    print_header("SELECT INTERVIEW TOPIC")
    
    topics = list(Config.INTERVIEW_TOPICS.keys())
    for i, topic in enumerate(topics, 1):
        print(f"  {i}. {topic.replace('_', ' ').title()}")
    
    while True:
        try:
            choice = int(input("\nEnter topic number (1-4): "))
            if 1 <= choice <= len(topics):
                return topics[choice - 1]
            else:
                print(f"Please enter a number between 1 and {len(topics)}")
        except ValueError:
            print("Invalid input. Please enter a number.")


def select_difficulty() -> str:
    """Let user select difficulty level."""
    print_header("SELECT DIFFICULTY LEVEL")
    
    for i, level in enumerate(Config.DIFFICULTY_LEVELS, 1):
        print(f"  {i}. {level.capitalize()}")
    
    while True:
        try:
            choice = int(input("\nEnter difficulty number (1-3): "))
            if 1 <= choice <= len(Config.DIFFICULTY_LEVELS):
                return Config.DIFFICULTY_LEVELS[choice - 1]
            else:
                print(f"Please enter a number between 1 and {len(Config.DIFFICULTY_LEVELS)}")
        except ValueError:
            print("Invalid input. Please enter a number.")


def run_interview():
    """Main interview loop."""
    try:
        # Selection phase
        topic = select_topic()
        difficulty = select_difficulty()
        
        # Start session
        print_section(f"Starting {difficulty.upper()} {topic.upper()} Interview")
        session = InterviewSession(topic, difficulty)
        
        print("Initializing interviewer...\n")
        opening_question = session.start()
        
        print("INTERVIEWER:")
        print(opening_question)
        
        # Interview loop
        while session.turn_count < Config.MAX_CONVERSATION_TURNS:
            print("\n" + "-" * 60)
            candidate_answer = input("\nYOUR ANSWER (or 'quit' to end): ").strip()
            
            if candidate_answer.lower() == 'quit':
                print("\nEnding interview...")
                break
            
            if not candidate_answer:
                print("Please provide an answer.")
                continue
            
            print("\nInterviewer is thinking...\n")
            interviewer_response = session.submit_answer(candidate_answer)
            
            print("INTERVIEWER:")
            print(interviewer_response)
        
        # Session summary
        print_section("INTERVIEW ENDED")
        session_data = session.end_session()
        print(f"Topic: {session_data['topic'].replace('_', ' ').title()}")
        print(f"Difficulty: {session_data['difficulty'].capitalize()}")
        print(f"Questions asked: {session_data['turn_count']}")
        print(f"\nThank you for practicing! Review the conversation above for feedback.")
        
    except KeyboardInterrupt:
        print("\n\nInterview interrupted.")
        sys.exit(0)
    except Exception as e:
        print(f"\nError: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    run_interview()
