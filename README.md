# Breathe ESG — Activity ingestion & review prototype

Django REST + React (Vite) app for uploading SAP fuel, utility electricity, and corporate travel CSVs; normalizing to GHG **activity** records; and analyst review with audit trail.

## Live deployment

| Environment | URL |
|-------------|-----|
| Production | **Deploy pending** — see [Deploy to Render](#deploy-to-render) |. 

After deploy, set `CORS_ALLOWED_ORIGINS` to your static site URL and `DJANGO_ALLOWED_HOSTS` to your API host.

## Quick start (Docker — recommended)

Requires [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
cd C:\Users\Sandeep Parmar\Projects\breathe-esg-prototype
docker compose up --build
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| API | http://localhost:8000/api/ |
| Admin | http://localhost:8000/admin/ |

Demo data loads automatically on first backend start.

### Demo credentials

| Role | Username | Password |
|------|----------|----------|
| Analyst | `analyst` | `analyst` |
| Admin | `admin` | `admin` |

**Analyst:** approve/reject activities. **Admin:** can also lock/unlock records for audit.

## Local development (without Docker)

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Start PostgreSQL (or `set USE_SQLITE=true` for quick tests only).

```bash
set POSTGRES_HOST=localhost
python manage.py migrate
python manage.py load_demo_data
python manage.py runserver
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api` to `http://localhost:8000`.

## Project layout

```
backend/          Django + DRF
frontend/         React + Vite
samples/          Realistic CSV fixtures
MODEL.md          Schema & workflows
DECISIONS.md      Architecture choices
TRADEOFFS.md      Scope limits (3 items)
SOURCES.md        CSV format research
docker-compose.yml
render.yaml       Render Blueprint
```

## API highlights

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/auth/login/` | POST | Session login |
| `/api/upload/` | POST multipart | `data_source_id` + `file` |
| `/api/dashboard/` | GET | Queue counts |
| `/api/activities/?queue=pending` | GET | Review queues |
| `/api/activities/:id/review/` | POST | `{ "action": "approve" \| "reject" \| "lock" }` |

## Deploy to Render

1. Push repo to GitHub (git required locally).
2. [Render Dashboard](https://dashboard.render.com/) → **New Blueprint** → connect repo → use `render.yaml`.
3. Set environment variables:
   - `DJANGO_ALLOWED_HOSTS` = your API hostname
   - `CORS_ALLOWED_ORIGINS` = your frontend URL (e.g. `https://breathe-esg-web.onrender.com`)
   - `VITE_API_URL` = your API URL (frontend build)
4. Run `python manage.py load_demo_data` via Render shell once.

Update the live URL table at the top of this README after deploy.

## Management commands

```bash
python manage.py load_demo_data   # tenant, users, sample CSV ingestion
```

## License

Prototype for Breathe ESG intern assignment — not production software.
