# Personal Daily Assistant Backend

FastAPI backend for the personal daily assistant MVP.

## Local development

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp ../.env.example .env
uvicorn app.main:app --reload
```

Configuration is loaded from unprefixed environment variables in `.env`:

```env
DATABASE_URL=sqlite:///./assistant.db
CORS_ORIGINS=http://localhost:3000
SCHEDULER_ENABLED=false
LLM_PROVIDER=openai
LLM_MODEL=gpt-4.1-mini
```

Set `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or the `OPENAI_COMPATIBLE_*` values for LLM
providers. Set `TAVILY_API_KEY` to enable search-backed functionality.

Health check:

```bash
curl http://localhost:8000/health
```

## Tests

```bash
pytest -v
```
