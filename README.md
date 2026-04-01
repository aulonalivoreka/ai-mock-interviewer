# AI Mock Interviewer

A terminal-based app to practice technical interviews via conversation with an LLM.

## Project Overview

This project helps you practice for technical interviews by having back-and-forth conversations with an AI interviewer. It supports multiple interview types (system design, algorithms, behavioral, databases) and difficulty levels.

### Phase 1: MVP (Current)
- ✅ Multi-turn conversation management
- ✅ Topic and difficulty selection
- ✅ Persona-based prompting
- ✅ CLI interface

### Future Phases
- Phase 2: Structured feedback with JSON parsing
- Phase 3: SQLite persistence and session history
- Phase 4: Web UI and analytics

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

Follow the prompts to:
1. Select an interview topic
2. Choose a difficulty level (junior, mid, senior)
3. Answer interview questions
4. Get feedback on your responses

Type `quit` at any time to end the interview.

## Architecture

### Core Components

- **`config.py`**: Configuration, topics, difficulty levels
- **`llm_client.py`**: OpenAI API integration
- **`interview_session.py`**: Interview state management and multi-turn logic
- **`cli.py`**: Terminal user interface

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

## Configuration

Edit `config.py` to:
- Change the LLM model
- Adjust temperature (creativity) setting
- Modify system prompts for each interviewer type
- Set max conversation length

## Cost Considerations

Each API call uses tokens. For Phase 1 testing:
- Average interview: ~2,000-5,000 tokens
- Estimated cost: $0.05-0.15 per interview with gpt-4-turbo
- Set API rate limits if needed

## Next Steps

Phase 2 will add:
- Structured feedback (scores, improvement areas)
- JSON response parsing
- Session end report

Phase 3 will add:
- SQLite database for session history
- Resume past sessions
- Progress tracking

## Notes

- This is a practice tool; interviewer feedback is generative and should supplement real interview prep
- Experiment with different topics and difficulties
- The LLM's responses improve with better prompt engineering
