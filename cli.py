#!/usr/bin/env python3
"""
CLI interface for the AI Mock Interviewer.
Run: python cli.py
"""

import sys
import json
from interview_session import InterviewSession
from config import Config
from utils import RateLimitException, TimeoutException, APIException
from logger import get_logger
from database import InterviewDatabase

logger = get_logger()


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


def print_error(text: str):
    """Print an error message."""
    print("\n❌ ERROR: " + text + "\n")


def print_warning(text: str):
    """Print a warning message."""
    print("\n⚠️  WARNING: " + text + "\n")


def print_info(text: str):
    """Print an info message."""
    print(f"\nℹ️  {text}\n")


def print_structured_feedback(feedback: dict):
    """Print structured feedback from the interviewer."""
    print_section("STRUCTURED FEEDBACK")

    overall = feedback.get("overall_score", 0)
    scores = feedback.get("scores", {})
    strengths = feedback.get("strengths", [])
    improvements = feedback.get("improvement_areas", [])
    summary = feedback.get("summary", "")
    next_steps = feedback.get("next_steps", [])

    print(f"Overall Score: {overall}/10")
    print("\nDetailed Scores:")
    print(f"  - Clarity: {scores.get('clarity', 0)}/10")
    print(f"  - Technical Depth: {scores.get('technical_depth', 0)}/10")
    print(f"  - Communication: {scores.get('communication', 0)}/10")
    print(f"  - Problem Solving: {scores.get('problem_solving', 0)}/10")

    if strengths:
        print("\nStrengths:")
        for item in strengths:
            print(f"  - {item}")

    if improvements:
        print("\nAreas to Improve:")
        for item in improvements:
            print(f"  - {item}")

    if summary:
        print("\nSummary:")
        print(f"  {summary}")

    if next_steps:
        print("\nNext Steps:")
        for item in next_steps:
            print(f"  - {item}")


def show_main_menu() -> str:
    """Show main menu and get user choice."""
    print_header("AI MOCK INTERVIEWER")
    print("What would you like to do?\n")
    print("  1. Start new interview")
    print("  2. View past interviews")
    print("  3. View statistics")
    print("  4. Export all sessions")
    print("  5. Exit")
    print("  6. Topic recommendations")
    
    while True:
        choice = input("\nEnter your choice (1-6): ").strip()
        if choice in ["1", "2", "3", "4", "5", "6"]:
            return choice
        print("Please enter a number between 1 and 6.")


def show_session_history() -> None:
    """Display list of past interview sessions."""
    print_section("INTERVIEW HISTORY")
    
    db = InterviewDatabase()
    sessions = db.list_sessions(limit=50)
    
    if not sessions:
        print("No past interviews found.\n")
        return
    
    print(f"Found {len(sessions)} past interviews:\n")
    for i, session in enumerate(sessions, 1):
        topic = session["topic"].replace("_", " ").title()
        difficulty = session["difficulty"].capitalize()
        score = session["overall_score"] or "N/A"
        created = session["created_at"][:10] if session["created_at"] else "N/A"
        
        print(f"{i}. {topic} ({difficulty}) - Score: {score}/10 - {created}")
    
    print("\nEnter session number to view details, or press Enter to go back: ", end="")
    choice = input().strip()
    
    if choice.isdigit() and 1 <= int(choice) <= len(sessions):
        session_id = sessions[int(choice) - 1]["id"]
        show_session_details(session_id, db)


def show_session_details(session_id: int, db: InterviewDatabase) -> None:
    """Display details of a specific session."""
    session_data = db.get_session(session_id)
    if not session_data:
        print_error("Session not found.")
        return
    
    print_section(f"SESSION #{session_id} DETAILS")
    
    session = session_data["session"]
    messages = session_data["messages"]
    feedback = session_data["feedback"]
    
    print(f"Topic: {session['topic'].replace('_', ' ').title()}")
    print(f"Difficulty: {session['difficulty'].capitalize()}")
    print(f"Date: {session['created_at'][:10]}")
    print(f"Questions Asked: {session['turn_count']}")
    
    print("\n--- Conversation Transcript ---\n")
    for msg in messages:
        role = "You" if msg["role"] == "user" else "Interviewer"
        content = msg["content"][:100] + "..." if len(msg["content"]) > 100 else msg["content"]
        print(f"{role}: {content}")
    
    print()
    print_structured_feedback(feedback)    
    # Export options
    print("\n" + "-" * 60)
    print("\nExport this session:")
    print("  1. Export as Markdown")
    print("  2. Export as JSON")
    print("  3. Back to history")
    
    while True:
        choice = input("\nEnter choice (1-3): ").strip()
        if choice == "1":
            filename = f"interview_session_{session_id}.md"
            if db.export_session_markdown(session_id, filename):
                print_info(f"Session exported to {filename}")
            else:
                print_error("Failed to export session.")
            break
        elif choice == "2":
            filename = f"interview_session_{session_id}.json"
            if db.export_session_json(session_id, filename):
                print_info(f"Session exported to {filename}")
            else:
                print_error("Failed to export session.")
            break
        elif choice == "3":
            break
        else:
            print("Please enter 1, 2, or 3.")

def select_topic() -> str:
    """Let user select an interview topic."""
    print_header("SELECT INTERVIEW TOPIC")
    
    topics = list(Config.INTERVIEW_TOPICS.keys())
    for i, topic in enumerate(topics, 1):
        print(f"  {i}. {topic.replace('_', ' ').title()}")
    
    while True:
        try:
            choice = input("\nEnter topic number (1-4): ").strip()
            if not choice:
                print("Please enter a number.")
                continue
            choice_int = int(choice)
            if 1 <= choice_int <= len(topics):
                return topics[choice_int - 1]
            else:
                print(f"Please enter a number between 1 and {len(topics)}")
        except ValueError:
            print("Invalid input. Please enter a number.")
        except KeyboardInterrupt:
            raise


def select_difficulty() -> str:
    """Let user select difficulty level."""
    print_header("SELECT DIFFICULTY LEVEL")
    
    for i, level in enumerate(Config.DIFFICULTY_LEVELS, 1):
        print(f"  {i}. {level.capitalize()}")
    
    while True:
        try:
            choice = input("\nEnter difficulty number (1-3): ").strip()
            if not choice:
                print("Please enter a number.")
                continue
            choice_int = int(choice)
            if 1 <= choice_int <= len(Config.DIFFICULTY_LEVELS):
                return Config.DIFFICULTY_LEVELS[choice_int - 1]
            else:
                print(f"Please enter a number between 1 and {len(Config.DIFFICULTY_LEVELS)}")
        except ValueError:
            print("Invalid input. Please enter a number.")
        except KeyboardInterrupt:
            raise


def handle_api_error(error: Exception) -> bool:
    """
    Handle API errors gracefully.
    
    Args:
        error: The exception that occurred
    
    Returns:
        True if user wants to retry, False to exit
    """
    if isinstance(error, RateLimitException):
        print_error("API rate limited. This usually resolves in a few minutes.")
    elif isinstance(error, TimeoutException):
        print_error("API request timed out. Check your internet connection.")
    elif isinstance(error, APIException):
        print_error(str(error))
    else:
        print_error(f"Unexpected error: {str(error)}")
    
    logger.error(f"API error encountered: {type(error).__name__}: {str(error)}")
    
    while True:
        choice = input("Would you like to (R)etry, (Q)uit, or (S)tart a new interview? ").strip().lower()
        if choice == 'r':
            return True
        elif choice == 'q':
            return False
        elif choice == 's':
            return 'new'
        else:
            print("Please enter 'R', 'Q', or 'S'.")


def run_interview(topic: str = None, difficulty: str = None):
    """Main interview loop."""
    try:
        # Selection phase
        if topic is None:
            topic = select_topic()
        if difficulty is None:
            difficulty = select_difficulty()
        
        # Start session
        print_section(f"Starting {difficulty.upper()} {topic.upper()} Interview")
        
        while True:
            try:
                print("Initializing interviewer...\n")
                session = InterviewSession(topic, difficulty)
                opening_question = session.start()
                
                print("INTERVIEWER:")
                print(opening_question)
                break
            except (RateLimitException, TimeoutException, APIException) as e:
                result = handle_api_error(e)
                if result is False:
                    return
                elif result == 'new':
                    topic = select_topic()
                    difficulty = select_difficulty()
                    print_section(f"Starting {difficulty.upper()} {topic.upper()} Interview")
        
        # Interview loop
        while session.turn_count < Config.MAX_CONVERSATION_TURNS:
            print("\n" + "-" * 60)
            try:
                candidate_answer = input("\nYOUR ANSWER (or 'quit' to end): ").strip()
                
                if candidate_answer.lower() == 'quit':
                    print("\nEnding interview...")
                    break
                
                if not candidate_answer:
                    print("Please provide an answer.")
                    continue
                
                print("\nInterviewer is thinking...\n")
                
                # Try to submit answer with error handling
                while True:
                    try:
                        interviewer_response = session.submit_answer(candidate_answer)
                        print("INTERVIEWER:")
                        print(interviewer_response)
                        break
                    except (RateLimitException, TimeoutException, APIException) as e:
                        result = handle_api_error(e)
                        if result is False:
                            print("Ending interview...")
                            return
                        elif result == 'new':
                            print("Starting new interview...")
                            return run_interview()
                        # If result is True, retry
                        print("Retrying...")
                        print("\nInterviewer is thinking...\n")
            
            except KeyboardInterrupt:
                print("\n\nInterview interrupted.")
                return
        
        # Session summary
        print_section("INTERVIEW ENDED")
        session_data = session.end_session()
        print(f"Topic: {session_data['topic'].replace('_', ' ').title()}")
        print(f"Difficulty: {session_data['difficulty'].capitalize()}")
        print(f"Questions asked: {session_data['turn_count']}")
        print_structured_feedback(session_data.get("feedback", {}))
        print(f"\nThank you for practicing! Review the conversation above for feedback.")
        
    except ValueError as e:
        print_error(str(e))
        logger.error(f"Validation error: {str(e)}")
        return
    except APIException as e:
        print_error(f"Failed to initialize: {str(e)}")
        logger.error(f"Initialization error: {str(e)}")
        return
    except KeyboardInterrupt:
        print("\n\nExiting AI Mock Interviewer.")
        sys.exit(0)
    except Exception as e:
        print_error(f"Unexpected error: {str(e)}")
        logger.error(f"Unexpected error: {type(e).__name__}: {str(e)}", exc_info=True)
        return


def show_statistics() -> None:
    """Display interview statistics."""
    print_section("INTERVIEW STATISTICS")
    
    db = InterviewDatabase()
    stats = db.get_stats()
    
    print(f"Total Interviews: {stats['total_sessions']}")
    print(f"Average Score: {stats['average_score']}/10")
    
    if stats["by_topic"]:
        print("\nBy Topic:")
        for item in stats["by_topic"]:
            print(f"  - {item['topic'].replace('_', ' ').title()}: {item['count']} interviews, avg score {item['avg_score']}")
    
    if stats["by_difficulty"]:
        print("\nBy Difficulty:")
        for item in stats["by_difficulty"]:
            print(f"  - {item['difficulty'].capitalize()}: {item['count']} interviews, avg score {item['avg_score']}")
    
    print()


def show_recommendations() -> None:
    """Compute and display topic recommendations based on past sessions."""
    print_section("TOPIC RECOMMENDATIONS")

    db = InterviewDatabase()
    from recommendations import generate_recommendations

    recs = generate_recommendations(db, top_n=5)
    if not recs:
        print_info("Not enough data to generate recommendations. Do a few interviews first.")
        return

    for i, r in enumerate(recs, 1):
        print(f"{i}. Topic: {r['topic'].replace('_', ' ').title()} - Avg Overall: {r['averages']['avg_overall']}/10")
        print(f"   Weakest: {r['weakest_dimension']}")
        print("   Suggestions:")
        for s in r['suggestions']:
            print(f"     - {s}")
        print()

    print("Practice from recommendations:")
    print("  Enter recommendation number to start an interview on that topic")
    print("  Or press Enter to go back")

    choice = input("\nYour choice: ").strip()
    if not choice:
        return

    if not choice.isdigit() or not (1 <= int(choice) <= len(recs)):
        print_warning("Invalid selection. Returning to menu.")
        return

    selected = recs[int(choice) - 1]
    recommended_topic = selected["topic"]
    print_info(f"Starting interview for recommended topic: {recommended_topic.replace('_', ' ').title()}")
    selected_difficulty = select_difficulty()
    run_interview(topic=recommended_topic, difficulty=selected_difficulty)


def export_all_sessions() -> None:
    """Export all sessions to files."""
    print_section("EXPORT ALL SESSIONS")
    
    db = InterviewDatabase()
    sessions = db.list_sessions(limit=1000)
    
    if not sessions:
        print_info("No sessions to export.")
        return
    
    print(f"Found {len(sessions)} sessions.")
    print("\nExport format:")
    print("  1. Markdown (one file per session, human-readable)")
    print("  2. JSON (one file per session, machine-readable)")
    print("  3. Single JSON file (all sessions combined)")
    print("  4. Cancel")
    
    while True:
        choice = input("\nEnter choice (1-4): ").strip()
        
        if choice == "1":
            for session in sessions:
                filename = f"session_{session['id']}_{session['topic']}.md"
                db.export_session_markdown(session['id'], filename)
            print_info(f"Exported {len(sessions)} sessions as Markdown files")
            break
        
        elif choice == "2":
            for session in sessions:
                filename = f"session_{session['id']}_{session['topic']}.json"
                db.export_session_json(session['id'], filename)
            print_info(f"Exported {len(sessions)} sessions as JSON files")
            break
        
        elif choice == "3":
            all_data = [db.get_session(s['id']) for s in sessions]
            try:
                with open("all_sessions.json", "w") as f:
                    json.dump(all_data, f, indent=2)
                print_info(f"Exported all {len(sessions)} sessions to all_sessions.json")
            except Exception as e:
                print_error(f"Failed to export: {str(e)}")
            break
        
        elif choice == "4":
            break
        
        else:
            print("Please enter 1, 2, 3, or 4.")


def main_loop():
    """Main application loop with menu."""
    while True:
        try:
            choice = show_main_menu()
            
            if choice == "1":
                run_interview()
            elif choice == "2":
                show_session_history()
            elif choice == "3":
                show_statistics()
            elif choice == "4":
                export_all_sessions()
            elif choice == "5":
                print("\nGoodbye!\n")
                sys.exit(0)
            elif choice == "6":
                show_recommendations()
        
        except KeyboardInterrupt:
            print("\n\nExiting AI Mock Interviewer.")
            sys.exit(0)
        except Exception as e:
            print_error(f"Unexpected error: {str(e)}")
            logger.error(f"Unexpected error: {type(e).__name__}: {str(e)}", exc_info=True)


if __name__ == "__main__":
    try:
        logger.info("AI Mock Interviewer started")
        main_loop()
        logger.info("AI Mock Interviewer ended normally")
    except Exception as e:
        logger.critical(f"Critical error: {type(e).__name__}: {str(e)}", exc_info=True)
        sys.exit(1)
