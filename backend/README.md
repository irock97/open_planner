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

Health check:

```bash
curl http://localhost:8000/health
```

## Tests

```bash
pytest -v
```
