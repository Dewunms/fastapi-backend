# FastAPI Items API

A simple, production-style CRUD API with:
- ✅ Validation (price > 0, quantity ≥ 0)
- 🔑 JWT auth (login → token → protected routes)
- 🗄️ SQLite via SQLAlchemy (easily switchable to Postgres)
- 🌐 CORS enabled for local React/Angular dev

## Tech
FastAPI · Pydantic v2 · SQLAlchemy ORM · Passlib (bcrypt) · python-jose (JWT) · SQLite

## Endpoints (summary)
- `POST /token` — login with `admin / admin123` → returns JWT
- `GET /items` — list items (public)
- `GET /items/{id}` — get one (public)
- `POST /items` — create (requires Bearer token)
- `PUT /items/{id}` — update (requires Bearer token)
- `DELETE /items/{id}` — delete (requires Bearer token)

## Run locally

```bash
# 1) create and activate venv (Windows PowerShell)
python -m venv .venv
. .\.venv\Scripts\Activate.ps1

# 2) install deps
pip install -U pip
pip install fastapi uvicorn sqlalchemy pydantic passlib[bcrypt] python-jose python-multipart

# 3) start API
uvicorn app:app --reload
# http://127.0.0.1:8000/docs
