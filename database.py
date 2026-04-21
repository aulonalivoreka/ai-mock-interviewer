import sqlite3
import json
import os
from datetime import datetime
from typing import List, Dict, Optional
from logger import get_logger

logger = get_logger()

DB_FILE = "interview_history.db"


class InterviewDatabase:
    """Manages SQLite database for interview session history."""

    def __init__(self):
        self.db_file = DB_FILE
        self._ensure_db_exists()

    def _get_connection(self):
        """Get a database connection."""
        return sqlite3.connect(self.db_file)

    def _ensure_db_exists(self):
        """Create database and tables if they don't exist."""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Sessions table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                ended_at TIMESTAMP,
                turn_count INTEGER DEFAULT 0,
                overall_score REAL,
                clarity_score REAL,
                depth_score REAL,
                communication_score REAL,
                problem_solving_score REAL,
                summary TEXT
            )
            """
        )

        # Messages table (stores conversation turns)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                turn_order INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            )
            """
        )

        # Feedback table (stores structured feedback)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL UNIQUE,
                strengths TEXT,
                improvement_areas TEXT,
                next_steps TEXT,
                full_feedback TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            )
            """
        )

        conn.commit()
        conn.close()
        logger.info(f"Database initialized: {self.db_file}")

    def save_session(
        self,
        topic: str,
        difficulty: str,
        messages: List[Dict],
        feedback: Dict,
    ) -> int:
        """
        Save a completed interview session to database.

        Args:
            topic: Interview topic
            difficulty: Difficulty level
            messages: List of message dicts
            feedback: Structured feedback dict

        Returns:
            Session ID
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Insert session record
            scores = feedback.get("scores", {})
            cursor.execute(
                """
                INSERT INTO sessions (
                    topic, difficulty, ended_at, turn_count,
                    overall_score, clarity_score, depth_score,
                    communication_score, problem_solving_score, summary
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    topic,
                    difficulty,
                    datetime.now().isoformat(),
                    len(messages),
                    feedback.get("overall_score", 0),
                    scores.get("clarity", 0),
                    scores.get("technical_depth", 0),
                    scores.get("communication", 0),
                    scores.get("problem_solving", 0),
                    feedback.get("summary", ""),
                ),
            )

            session_id = cursor.lastrowid

            # Insert messages
            for turn_order, msg in enumerate(messages):
                cursor.execute(
                    """
                    INSERT INTO messages (session_id, role, content, turn_order)
                    VALUES (?, ?, ?, ?)
                    """,
                    (session_id, msg.get("role"), msg.get("content"), turn_order),
                )

            # Insert feedback
            cursor.execute(
                """
                INSERT INTO feedback (
                    session_id, strengths, improvement_areas, next_steps, full_feedback
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    json.dumps(feedback.get("strengths", [])),
                    json.dumps(feedback.get("improvement_areas", [])),
                    json.dumps(feedback.get("next_steps", [])),
                    json.dumps(feedback),
                ),
            )

            conn.commit()
            logger.info(f"Session {session_id} saved to database")
            return session_id

        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to save session: {str(e)}")
            raise
        finally:
            conn.close()

    def get_session(self, session_id: int) -> Optional[Dict]:
        """
        Retrieve a session with all its data.

        Args:
            session_id: Session ID

        Returns:
            Session dict or None if not found
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Get session record
            cursor.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
            session_row = cursor.fetchone()

            if not session_row:
                return None

            session_cols = [
                "id",
                "topic",
                "difficulty",
                "created_at",
                "ended_at",
                "turn_count",
                "overall_score",
                "clarity_score",
                "depth_score",
                "communication_score",
                "problem_solving_score",
                "summary",
            ]
            session_dict = dict(zip(session_cols, session_row))

            # Get messages
            cursor.execute(
                "SELECT role, content FROM messages WHERE session_id = ? ORDER BY turn_order",
                (session_id,),
            )
            messages = [
                {"role": row[0], "content": row[1]} for row in cursor.fetchall()
            ]

            # Get feedback
            cursor.execute(
                "SELECT full_feedback FROM feedback WHERE session_id = ?",
                (session_id,),
            )
            feedback_row = cursor.fetchone()
            feedback = json.loads(feedback_row[0]) if feedback_row else {}

            return {
                "session": session_dict,
                "messages": messages,
                "feedback": feedback,
            }

        finally:
            conn.close()

    def list_sessions(
        self,
        topic: Optional[str] = None,
        difficulty: Optional[str] = None,
        limit: int = 20,
    ) -> List[Dict]:
        """
        List sessions with optional filtering.

        Args:
            topic: Filter by topic (optional)
            difficulty: Filter by difficulty (optional)
            limit: Maximum number of sessions to return

        Returns:
            List of session summaries
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            query = "SELECT * FROM sessions WHERE 1=1"
            params = []

            if topic:
                query += " AND topic = ?"
                params.append(topic)

            if difficulty:
                query += " AND difficulty = ?"
                params.append(difficulty)

            query += " ORDER BY ended_at DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, params)
            rows = cursor.fetchall()

            cols = [
                "id",
                "topic",
                "difficulty",
                "created_at",
                "ended_at",
                "turn_count",
                "overall_score",
                "clarity_score",
                "depth_score",
                "communication_score",
                "problem_solving_score",
                "summary",
            ]

            sessions = [dict(zip(cols, row)) for row in rows]
            return sessions

        finally:
            conn.close()

    def get_stats(self) -> Dict:
        """
        Get overall interview statistics.

        Returns:
            Dict with stats (total sessions, avg score, by topic, etc.)
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Total sessions
            cursor.execute("SELECT COUNT(*) FROM sessions")
            total = cursor.fetchone()[0]

            # Average score
            cursor.execute("SELECT AVG(overall_score) FROM sessions WHERE overall_score > 0")
            avg_score = cursor.fetchone()[0] or 0

            # By topic
            cursor.execute(
                "SELECT topic, COUNT(*) as count, AVG(overall_score) as avg_score "
                "FROM sessions GROUP BY topic ORDER BY count DESC"
            )
            by_topic = [
                {"topic": row[0], "count": row[1], "avg_score": row[2]}
                for row in cursor.fetchall()
            ]

            # By difficulty
            cursor.execute(
                "SELECT difficulty, COUNT(*) as count, AVG(overall_score) as avg_score "
                "FROM sessions GROUP BY difficulty ORDER BY count DESC"
            )
            by_difficulty = [
                {"difficulty": row[0], "count": row[1], "avg_score": row[2]}
                for row in cursor.fetchall()
            ]

            return {
                "total_sessions": total,
                "average_score": round(avg_score, 2),
                "by_topic": by_topic,
                "by_difficulty": by_difficulty,
            }

        finally:
            conn.close()

    def delete_session(self, session_id: int) -> bool:
        """
        Delete a session and all related data.

        Args:
            session_id: Session ID

        Returns:
            True if successful, False otherwise
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Delete cascade
            cursor.execute("DELETE FROM feedback WHERE session_id = ?", (session_id,))
            cursor.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
            cursor.execute("DELETE FROM sessions WHERE id = ?", (session_id,))

            conn.commit()
            logger.info(f"Session {session_id} deleted")
            return True

        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to delete session: {str(e)}")
            return False

        finally:
            conn.close()

    def export_session_json(self, session_id: int, filepath: str) -> bool:
        """
        Export a session as JSON file.

        Args:
            session_id: Session ID
            filepath: Path to export to

        Returns:
            True if successful, False otherwise
        """
        session_data = self.get_session(session_id)
        if not session_data:
            return False

        try:
            with open(filepath, "w") as f:
                json.dump(session_data, f, indent=2)
            logger.info(f"Session {session_id} exported to {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to export session: {str(e)}")
            return False

    def export_session_markdown(self, session_id: int, filepath: str) -> bool:
        """
        Export a session as a formatted Markdown file.

        Args:
            session_id: Session ID
            filepath: Path to export to

        Returns:
            True if successful, False otherwise
        """
        session_data = self.get_session(session_id)
        if not session_data:
            return False

        try:
            session = session_data["session"]
            messages = session_data["messages"]
            feedback = session_data["feedback"]

            # Build Markdown content
            md_lines = []
            md_lines.append(f"# Interview Session #{session_id}")
            md_lines.append("")

            # Metadata
            md_lines.append("## Session Information")
            md_lines.append(f"- **Topic**: {session['topic'].replace('_', ' ').title()}")
            md_lines.append(f"- **Difficulty**: {session['difficulty'].capitalize()}")
            md_lines.append(f"- **Date**: {session['created_at'][:10]}")
            md_lines.append(f"- **Time**: {session['created_at'][11:19]}")
            md_lines.append(f"- **Questions Asked**: {session['turn_count']}")
            md_lines.append("")

            # Scores
            md_lines.append("## Performance Scores")
            md_lines.append(f"- **Overall Score**: {session['overall_score']}/10")
            md_lines.append(f"- **Clarity**: {session['clarity_score']}/10")
            md_lines.append(f"- **Technical Depth**: {session['depth_score']}/10")
            md_lines.append(f"- **Communication**: {session['communication_score']}/10")
            md_lines.append(f"- **Problem Solving**: {session['problem_solving_score']}/10")
            md_lines.append("")

            # Conversation Transcript
            md_lines.append("## Interview Transcript")
            md_lines.append("")
            for msg in messages:
                role = "**You**" if msg["role"] == "user" else "**Interviewer**"
                content = msg["content"]
                md_lines.append(f"{role}:")
                md_lines.append("")
                md_lines.append(content)
                md_lines.append("")

            # Feedback
            md_lines.append("## Feedback")
            md_lines.append("")

            if feedback.get("summary"):
                md_lines.append("### Summary")
                md_lines.append(feedback["summary"])
                md_lines.append("")

            strengths = feedback.get("strengths", [])
            if strengths:
                md_lines.append("### Strengths")
                for item in strengths:
                    md_lines.append(f"- {item}")
                md_lines.append("")

            improvements = feedback.get("improvement_areas", [])
            if improvements:
                md_lines.append("### Areas to Improve")
                for item in improvements:
                    md_lines.append(f"- {item}")
                md_lines.append("")

            next_steps = feedback.get("next_steps", [])
            if next_steps:
                md_lines.append("### Next Steps")
                for item in next_steps:
                    md_lines.append(f"- {item}")
                md_lines.append("")

            # Write to file
            with open(filepath, "w") as f:
                f.write("\n".join(md_lines))

            logger.info(f"Session {session_id} exported to Markdown: {filepath}")
            return True

        except Exception as e:
            logger.error(f"Failed to export session to Markdown: {str(e)}")
            return False
