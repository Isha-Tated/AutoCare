# AutoCare — Vehicle Service & Diagnostics Management System

A Flask REST API for registering vehicles, tracking service history, recording
diagnostic trouble codes (DTCs), scheduling maintenance and reporting on fleet health.

**Stack:** Python · Flask · Blueprints · SQLAlchemy · Flask-JWT-Extended · Marshmallow · Pytest · Docker · OpenAPI/Swagger

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run.py            # http://127.0.0.1:5000/apidocs  (Swagger UI)
pytest                   # run the test suite
```
SQLite is used by default. Set `DATABASE_URL` for PostgreSQL, or run `docker compose up --build`
(API on http://localhost:8000/apidocs).

## Endpoints
| Area | Endpoints |
|---|---|
| Auth | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` |
| Vehicles | `GET/POST /api/vehicles`, `GET/PUT/PATCH/DELETE /api/vehicles/<id>` — filters: `status`, `make`, `registration_number`, `q`, `page`, `per_page` |
| Services | `GET/POST /api/vehicles/<id>/services`, `PATCH/DELETE /api/services/<id>` |
| Maintenance | `GET /api/maintenance/upcoming?days=30` (includes overdue) |
| Diagnostics | `GET/POST /api/vehicles/<id>/diagnostics`, `GET /api/diagnostics`, `PATCH /api/diagnostics/<id>/resolve` |
| Reports | `GET /api/reports/summary`, `GET /api/reports/vehicles/<id>/health` |

## Design notes
- **App factory + Blueprints**: one blueprint per domain; `create_app(config)` makes testing trivial.
- **Ownership isolation**: every query is scoped to the JWT user; other users' records return 404.
- **Validation** with Marshmallow (VIN format, DTC format like `P0301`, no future service dates).
- **Central error handling** returns consistent JSON errors (401/404/409/422/500).
- **Health score** is deliberately explainable: 100 − penalties for open DTCs (low 5 / medium 10 /
  high 20 / critical 35) − 15 if service is overdue; the response lists the contributing factors.
- Adding a service record with a higher odometer reading updates the vehicle's mileage.

## Quick example
```bash
curl -X POST localhost:5000/api/auth/register -H 'Content-Type: application/json' \
  -d '{"name":"Aarav","email":"a@x.com","password":"password123"}'
TOKEN=$(curl -s -X POST localhost:5000/api/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"a@x.com","password":"password123"}' | python -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
curl -X POST localhost:5000/api/vehicles -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"vin":"WBA8E9C50GK123456","registration_number":"MH01AB1234","make":"BMW","model":"320d","year":2020}'
```

## Ideas to extend
Alembic migrations, role-based access (mechanic/admin), refresh tokens, GitHub Actions CI, rate limiting.

## Web frontend
The project now includes a responsive browser UI served by Flask at `http://127.0.0.1:5000/`.
It uses the existing JWT-protected API and includes registration/login, overview metrics, vehicle
management, maintenance schedule, diagnostics, and service history. Frontend assets are in
`app/static/` (`index.html`, `app.css`, `app.js`). No separate Node build step is required.

After installing dependencies, start the app with `python run.py`, then open the root URL.

## AutoCare AI Assistant

The sidebar **Ask AutoCare Assistant** button and the floating sparkle button open the chat panel. The chat is backed by a server-side OpenAI-compatible Chat Completions API and receives only the signed-in user's vehicle, service-history, and diagnostic records as context.

### Configure the AI provider

1. Create an API key with your AI provider. For the default configuration, use an OpenAI API key.
2. Set the following environment variables before starting Flask:

   **Windows PowerShell**
   ```powershell
   $env:OPENAI_API_KEY="your_api_key_here"
   $env:OPENAI_MODEL="gpt-4o-mini"
   python run.py
   ```

   **macOS/Linux**
   ```bash
   export OPENAI_API_KEY="your_api_key_here"
   export OPENAI_MODEL="gpt-4o-mini"
   python run.py
   ```

3. Sign in and click **Ask AutoCare Assistant**. You can also click the floating sparkle button at the bottom-right.

The API key is read only by Flask and is never sent to the browser. Do not commit your real API key or put it in JavaScript. If the key is not configured, the assistant endpoint returns a clear setup message. `OPENAI_BASE_URL` can optionally point to an OpenAI-compatible API endpoint.

The assistant can use the current user's saved vehicle, service, and diagnostic records. Its responses are informational, not a confirmed vehicle diagnosis; safety-critical problems should be checked by a qualified mechanic.
