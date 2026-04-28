from typing import List, Dict
from collections import defaultdict
from database import InterviewDatabase


DEFAULT_RESOURCES = {
    "clarity": [
        "Practice structuring answers using STAR (Situation, Task, Action, Result)",
        "Speak slowly and summarize key points at the end of each answer",
    ],
    "technical_depth": [
        "Review core system design patterns and trade-offs",
        "Study benchmarks and complexity analyses for common algorithms",
    ],
    "communication": [
        "Practice explaining trade-offs aloud and using diagrams",
        "Record and review your spoken answers to improve delivery",
    ],
    "problem_solving": [
        "Solve 3-5 algorithmic problems per week, focusing on variants",
        "Practice breaking problems into subproblems and writing pseudocode",
    ],
}


def analyze_sessions(db: InterviewDatabase, limit: int = 1000) -> Dict[str, Dict]:
    """Aggregate session scores per topic and compute averages.

    Returns a mapping: topic -> {counts, avg_overall, avg_clarity, ...}
    """
    sessions = db.list_sessions(limit=limit)

    if not sessions:
        return {}

    agg = defaultdict(lambda: {
        "count": 0,
        "overall_sum": 0.0,
        "clarity_sum": 0.0,
        "technical_depth_sum": 0.0,
        "communication_sum": 0.0,
        "problem_solving_sum": 0.0,
    })

    for s in sessions:
        topic = s.get("topic", "unknown")
        agg_item = agg[topic]
        agg_item["count"] += 1
        agg_item["overall_sum"] += (s.get("overall_score") or 0)
        agg_item["clarity_sum"] += (s.get("clarity_score") or 0)
        agg_item["technical_depth_sum"] += (s.get("depth_score") or 0)
        agg_item["communication_sum"] += (s.get("communication_score") or 0)
        agg_item["problem_solving_sum"] += (s.get("problem_solving_score") or 0)

    results: Dict[str, Dict] = {}
    for topic, vals in agg.items():
        c = vals["count"]
        results[topic] = {
            "count": c,
            "avg_overall": round(vals["overall_sum"] / c, 2) if c else 0,
            "avg_clarity": round(vals["clarity_sum"] / c, 2) if c else 0,
            "avg_technical_depth": round(vals["technical_depth_sum"] / c, 2) if c else 0,
            "avg_communication": round(vals["communication_sum"] / c, 2) if c else 0,
            "avg_problem_solving": round(vals["problem_solving_sum"] / c, 2) if c else 0,
        }

    return results


def generate_recommendations(db: InterviewDatabase, top_n: int = 3) -> List[Dict]:
    """Return top_n weakest topics with suggested next steps.

    Each entry contains topic, averages, and a list of suggested actions.
    """
    analysis = analyze_sessions(db)
    if not analysis:
        return []

    # Score each topic by avg_overall (lower is weaker)
    ranked = sorted(
        [(topic, vals) for topic, vals in analysis.items()],
        key=lambda t: (t[1]["avg_overall"] if t[1] else 0)
    )

    recommendations: List[Dict] = []
    for topic, vals in ranked[:top_n]:
        # Identify weakest dimension for this topic
        dims = {
            "clarity": vals.get("avg_clarity", 0),
            "technical_depth": vals.get("avg_technical_depth", 0),
            "communication": vals.get("avg_communication", 0),
            "problem_solving": vals.get("avg_problem_solving", 0),
        }
        weakest_dim = min(dims.items(), key=lambda kv: kv[1])[0]

        # Build suggestions: include general resources and dimension-specific tips
        suggestions = []
        suggestions.extend(DEFAULT_RESOURCES.get(weakest_dim, []))

        # Add a generic next step based on counts
        if vals.get("count", 0) < 3:
            suggestions.append("Do more practice interviews in this topic to collect more data.")

        recommendations.append({
            "topic": topic,
            "averages": vals,
            "weakest_dimension": weakest_dim,
            "suggestions": suggestions,
        })

    return recommendations


if __name__ == "__main__":
    # Quick debug runner
    db = InterviewDatabase()
    recs = generate_recommendations(db, top_n=5)
    from pprint import pprint
    pprint(recs)
