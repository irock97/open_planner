# Personal Daily Assistant

Single-user daily assistant MVP with a FastAPI backend and Next.js dashboard.

## Run locally with Docker Compose

```bash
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

## Run frontend manually

```bash
cd frontend
npm install
npm run dev
```
