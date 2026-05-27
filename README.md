# Personal Daily Assistant

Single-user daily assistant MVP with a FastAPI backend and Next.js dashboard.

## Run locally with Docker Compose

```bash
cp .env.example .env
docker compose up
```

Open:

- Frontend: http://localhost:3000
- Backend health: http://localhost:8000/health

## Run backend manually

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp ../.env.example .env
uvicorn app.main:app --reload
```

Backend configuration uses unprefixed environment variables. The main local defaults are:

```env
DATABASE_URL=sqlite:///./assistant.db
CORS_ORIGINS=http://localhost:3000
SCHEDULER_ENABLED=false
```

LLM and search integrations can be configured in `.env` with `LLM_PROVIDER`, `LLM_MODEL`,
`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `OPENAI_COMPATIBLE_BASE_URL`,
`OPENAI_COMPATIBLE_API_KEY`, `OPENAI_COMPATIBLE_MODEL`, and `TAVILY_API_KEY`.

## Run frontend manually

```bash
cd frontend
npm install
npm run dev
```
