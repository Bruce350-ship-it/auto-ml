# Unified ML Platform

Notebook -> AutoML -> Prediction in a single app.

## Run locally

- Backend: Python 3.11
- Frontend: Node 20

```
# Backend
cd platform/backend
python -m venv .venv && .venv/Scripts/activate
pip install -r requirements.txt
uvicorn main:app --reload

# Frontend
cd ../frontend
npm install
npm run dev
```

## Docker

```
cd platform
docker compose up --build
```

Services:
- http://localhost:8000 (FastAPI)
- http://localhost:3000 (Next.js)




