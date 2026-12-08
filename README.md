# Smart Attendance Risk Predictor API

## Overview
FastAPI backend for the Smart Attendance Risk Predictor.

## Setup

### 1. Create Python virtual environment
```bash
python -m venv venv
```

### 2. Activate virtual environment
Windows:
```bash
venv\Scripts\activate
```
macOS/Linux:
```bash
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 4. Configure environment
Copy `.env.example` to `.env` and update the database URL and secret key.

### 5. Create the database
```bash
psql -U postgres -c "CREATE DATABASE attendance_tracker;"
```
Or via Docker:
```bash
docker run --name at-postgres -e POSTGRES_USER=postgres -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=attendance_tracker -p 5432:5432 -d postgres:16
```

### 6. Run database migrations
```bash
alembic upgrade head
```

### 7. Start the server
```bash
uvicorn app.main:app --reload --port 8001
```

Interactive API docs: http://127.0.0.1:8001/docs

## Running Tests
```bash
pytest -v
```

## Environment Variables
| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL async connection string | Required |
| `DATABASE_URL_TEST` | Test database (SQLite) | `./test.db` |
| `SECRET_KEY` | JWT signing secret (≥32 chars, enforced in production) | `change-this-in-production` |
| `APP_ENV` | `development` or `production` (gates docs + secret checks) | `development` |
| `DEBUG` | SQL echo + tracebacks (refused in production) | `false` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | 30 |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime | 7 |
| `ALGORITHM` | JWT algorithm | HS256 |
| `CORS_ORIGINS` | Comma-separated allowed origins | `http://localhost:5173` |
| `ATTENDANCE_EDIT_WINDOW_DAYS` | Faculty edit window | 7 |
| `MIN_ATTENDANCE_PCT` | Default attendance target | 75.00 |
| `LLM_ENABLED` / `LLM_API_KEY` / `LLM_MODEL` / `LLM_BASE_URL` | Optional recommendation rephrasing (off by default) | off |