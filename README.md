# AI Mock Interviewer

A terminal-based app to practice technical interviews via conversation with an LLM.

## Project Overview

This project helps you practice for technical interviews by having back-and-forth conversations with an AI interviewer. It supports multiple interview types (system design, algorithms, behavioral, databases) and difficulty levels.

### Phase 1: MVP (Current)
- ✅ Multi-turn conversation management
- ✅ Topic and difficulty selection
- ✅ Persona-based prompting
- ✅ CLI interface with menu
- ✅ Error handling with exponential backoff retry logic
- ✅ Comprehensive logging for debugging
- ✅ Graceful error recovery and user prompts
- ✅ Structured end-of-session feedback (JSON-based scores + improvements)
- ✅ SQLite persistence for session history
- ✅ View past interviews and statistics
- ✅ Export sessions as Markdown or JSON

### Future Phases
- Phase 2: Simple web UI for better UX
- Phase 3: Advanced analytics and progress tracking

## Setup 

### Prerequisites
- Python 3.8+
- OpenAI API key (or compatible LLM provider)

### Installation

1. **Clone the repository**
   ```bash
   cd /Users/aulonalivoreka/Documents/ai-mock-interviewer
   ```

2. **Create a virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On macOS/Linux
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and add your OpenAI API key
   ```

## Usage

Run the CLI:
```bash
python cli.py
```

### Main Menu
1. **Start new interview** - Begin a practice interview with a topic and difficulty level
2. **View past interviews** - Browse history, select a session to review detailed feedback
3. **View statistics** - See overall performance metrics by topic and difficulty
4. **Export all sessions** - Bulk export interviews as Markdown, JSON, or combined JSON
5. **Exit** - Quit the application
6. **Topic recommendations** - Get weakest-topic suggestions and start practice directly

### Topic Recommendations
- Analyzes your saved sessions and ranks weakest topics by average overall score
- Highlights weakest dimension per topic (clarity, depth, communication, problem solving)
- Suggests concrete next steps for improvement
- Lets you choose a recommended topic and immediately start a new interview

### Session Details & Export
When viewing a past interview, you can:
- View full conversation transcript
- See detailed feedback scores and improvements
- Export that session as:
  - **Markdown** - Human-readable format, great for sharing
  - **JSON** - Machine-readable, for analysis or archiving

### Interview Session
- Answer questions from the AI interviewer
- Type `quit` to end the interview at any time
- At the end, receive structured feedback with scores and improvement areas

### Data Storage
- All sessions are automatically saved to `interview_history.db`
- Conversations, feedback, and metrics are persisted
- You can review past interviews anytime from the history menu

## Architecture

### Core Components

- **`config.py`**: Configuration, topics, difficulty levels, retry settings
- **`llm_client.py`**: OpenAI API integration with retry logic and feedback generation
- **`interview_session.py`**: Interview state management and multi-turn logic
- **`cli.py`**: Terminal user interface with main menu and history browsing
- **`database.py`**: SQLite persistence layer for sessions and feedback
- **`logger.py`**: Logging configuration (file + console handlers)
- **`utils.py`**: Utility functions (retry decorator, validation, helpers)

### Message Flow

```
User Input
    ↓
CLI (cli.py)
    ↓
InterviewSession (interview_session.py)
    ↓
InterviewLLMClient (llm_client.py)
    ↓
OpenAI API
    ↓
Response flows back up and is displayed
```

## Interview Topics

- **System Design**: Architecture and scalability questions
- **Algorithms**: Data structures, complexity analysis, optimization
- **Behavioral**: Teamwork, decision-making, conflict resolution
- **Databases**: SQL, schema design, indexing, optimization

## Database Schema

The `interview_history.db` SQLite database contains:

### sessions table
- Session metadata: topic, difficulty, scores, timestamps
- Tracks overall score and per-dimension scores

### messages table
- Conversation transcript: all user and interviewer messages
- Turn order for each message

### feedback table
- Structured feedback (JSON): strengths, improvement areas, next steps
- Links to session record

This allows you to:
- Review past interview conversations
- Track progress over time
- Filter by topic and difficulty
- Export sessions as JSON

## Error Handling

The application includes robust error handling for common issues:

### API Errors
- **Rate Limits**: Automatically retries with exponential backoff
- **Timeouts**: Detects slow connections and retries
- **Connection Errors**: Retries temporary network issues
- **Missing API Key**: Clear error message on startup

### User Recovery
When an API error occurs, you have three options:
1. **Retry** - Try the question again
2. **Quit** - End the interview and exit
3. **Start New** - Begin a new interview with different topic/difficulty

### Logging
All errors and API calls are logged to `logs/interview_TIMESTAMP.log` for debugging.

Run time logs show in the console (warnings/errors only).
Full debug logs are in the log file.

## Customization

### Add a new interview topic
Edit `config.py` and add to `INTERVIEW_TOPICS`:
```python
"custom_topic": "You are an expert interviewer in custom_topic...",
```

### Change database location
Set `DB_FILE` in `database.py` to a custom path.

### Adjust feedback format
Edit the feedback JSON schema in `llm_client.py` `generate_structured_feedback()`.

## Export Formats

### Markdown Export
Each session exports as a readable Markdown file with:
- Session metadata (date, topic, difficulty)
- All performance scores
- Full conversation transcript
- Structured feedback with strengths and improvement areas
- Recommended next steps

Filename: `interview_session_{id}.md`

### JSON Export
Full structured data export with:
- Session record
- Complete message history
- Parsed feedback object

Filename: `interview_session_{id}.json` or `all_sessions.json` (bulk)

## Cost Considerations

Each API call uses tokens. For Phase 1 testing:
- Average interview: ~2,000-5,000 tokens
- Estimated cost: $0.05-0.15 per interview with gpt-4-turbo
- Set API rate limits if needed

## Next Steps

Phase 2 will add:
- Simple web UI (Flask + HTML/CSS)
- Visual progress dashboard
- Export interviews as PDF

Phase 3 will add:
- Advanced analytics
- Performance trends over time
- Recommendations based on weak areas (implemented in CLI)

## Notes

- This is a practice tool; interviewer feedback is generative and should supplement real interview prep
- Experiment with different topics and difficulties
- The LLM's responses improve with better prompt engineering
- Logs are saved to `logs/` directory for debugging
- Automatic retry with exponential backoff handles rate limits and temporary failures
- All errors are logged; check logs if you encounter issues
