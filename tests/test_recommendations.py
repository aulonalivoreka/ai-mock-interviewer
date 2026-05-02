import database
from database import InterviewDatabase
from recommendations import analyze_sessions, generate_recommendations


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


def test_generate_recommendations_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_FILE", str(tmp_path / "empty.db"))
    db = InterviewDatabase()

    recs = generate_recommendations(db, top_n=3)
    assert recs == []


def test_generate_recommendations_ranking_and_weak_dimension(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_FILE", str(tmp_path / "ranked.db"))
    db = InterviewDatabase()

    # Create sample sessions
    messages = [{"role": "user", "content": "Answer 1"}, {"role": "assistant", "content": "Q1"}]

    # Session A: system_design weak
    feedback_a = make_feedback(4, 3, 5, 4, 4)
    db.save_session("system_design", "mid", messages, feedback_a)

    # Session B: algorithms moderate
    feedback_b = make_feedback(6, 6, 6, 6, 6)
    db.save_session("algorithms", "junior", messages, feedback_b)

    # Session C: behavioral weak communication
    feedback_c = make_feedback(5, 7, 5, 3, 5)
    db.save_session("behavioral", "mid", messages, feedback_c)

    analysis = analyze_sessions(db)
    assert set(analysis.keys()) == {"system_design", "algorithms", "behavioral"}
    assert analysis["system_design"]["avg_overall"] == 4

    recs = generate_recommendations(db, top_n=3)
    assert isinstance(recs, list)
    assert len(recs) == 3
    # Lowest overall topic should be first
    assert recs[0]["topic"] == "system_design"
    assert recs[0]["weakest_dimension"] == "clarity"

    topics = {r["topic"] for r in recs}
    assert topics.issubset({"system_design", "algorithms", "behavioral"})
