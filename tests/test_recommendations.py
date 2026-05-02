import os
import shutil
import tempfile

from database import InterviewDatabase
from recommendations import generate_recommendations


def make_feedback(overall, clarity, depth, communication, problem_solving):
    return {
        "overall_score": overall,
        "scores": {
            "clarity": clarity,
            "technical_depth": depth,
            "communication": communication,
            "problem_solving": problem_solving,
        },
        "strengths": [],
        "improvement_areas": [],
        "summary": "",
        "next_steps": [],
    }


def test_generate_recommendations(tmp_path):
    # Use a temporary DB file
    db_file = tmp_path / "test_interviews.db"
    # Copy the module and adjust DB_FILE if needed by temporarily setting env var
    db = InterviewDatabase()

    # Clean any existing DB in working dir for test isolation
    if os.path.exists(db.db_file):
        try:
            os.remove(db.db_file)
        except Exception:
            pass

    # Create sample sessions
    messages = [{"role": "user", "content": "Answer 1"}, {"role": "assistant", "content": "Q1"}]

    # Session A: system_design weak
    feedback_a = make_feedback(4, 3, 5, 4, 4)
    sid_a = db.save_session("system_design", "mid", messages, feedback_a)

    # Session B: algorithms moderate
    feedback_b = make_feedback(6, 6, 6, 6, 6)
    sid_b = db.save_session("algorithms", "junior", messages, feedback_b)

    # Session C: behavioral weak communication
    feedback_c = make_feedback(5, 7, 5, 3, 5)
    sid_c = db.save_session("behavioral", "mid", messages, feedback_c)

    recs = generate_recommendations(db, top_n=3)
    # Should return up to 3 recommendations
    assert isinstance(recs, list)
    assert len(recs) >= 1

    # Ensure the topics in recommendations are among our sample topics
    topics = {r["topic"] for r in recs}
    assert topics.issubset({"system_design", "algorithms", "behavioral"})
