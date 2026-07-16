# Embeddable Widget & Lead-Capture Platform

A platform that lets a customer define a widget (popover / signup form / CTA), get a one-line `<script>` snippet, drop it on any external website, and have submissions flow back to your backend — captured, enriched, spam-filtered, and dashboarded.

## Architecture

```
owner (authed) ─► POST /widgets ─► widgets (tenant-isolated) ─► embed snippet

customer site ──<script src="/embed/widget.js">──► GET /embed/:id/config (cached, CORS) ─► render

visitor submits ─CORS POST /submissions─► validate ─► rate-limit/spam ─► enrich(IP→geo, fallback) ─► store ─► (safe side effect)

owner dashboard (authed) ◄── GET /dashboard/widgets/:id/submissions + stats
```

## Features

| Feature | Implementation |
|---|---|
| **Auth** | JWT-based (register/login), tenant-isolated |
| **Widget CRUD** | Create, read, update, delete widgets with embed snippet generation |
| **Config Delivery** | Public endpoint with `Cache-Control`, `ETag` headers, minimal JSON payload |
| **Embed Script** | Vanilla JS IIFE — fetches config, renders styled popup, posts submissions |
| **CORS** | Full preflight support (`OPTIONS`), `Access-Control-Allow-Origin: *` |
| **Validation** | Required field check, max length (500 chars), payload size limit (50 KB) |
| **Rate Limiting** | In-memory sliding window per IP + widget (10 req/min) |
| **Spam Controls** | Honeypot field + bot-speed detection (< 2s = bot) + suspicious URL heuristic |
| **Enrichment** | IP → Geo with 3-provider fallback chain (graceful degradation) |
| **Safe Side Effects** | Email/webhook fire-and-forget; failure never kills the submission |
| **Dashboard** | Authenticated submissions list + aggregated stats (total, today, spam, top countries) |
| **Tests** | CORS, validation, rate limiting, enrichment fallback, side-effect safety |

## Tech Stack

- **Backend:** Python 3.11+ / FastAPI
- **Database:** SQLite (via aiosqlite)
- **Auth:** JWT (python-jose + passlib/bcrypt)
- **Embed:** Vanilla JavaScript (IIFE)
- **Tests:** pytest + pytest-asyncio + httpx

## Setup & Run

```bash
# 1. Clone the repo
git clone https://github.com/narang25/Embeddable-Widget-Lead-Capture-Platform.git
cd Embeddable-Widget-Lead-Capture-Platform

# 2. Create a virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the server
fastapi dev main.py
```

The API will be available at `http://localhost:8000`.
Interactive docs (Swagger UI) at `http://localhost:8000/docs`.

## Quick Start (Demo)

### 1. Register & Login
```bash
# Register
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"demo","email":"demo@example.com","password":"pass123"}'

# Login (get token)
curl -X POST http://localhost:8000/auth/login \
  -d "username=demo&password=pass123"
```

### 2. Create a Widget
```bash
curl -X POST http://localhost:8000/widgets/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Newsletter","title":"Join our newsletter","fields":["email","name"]}'
```

### 3. Get the Embed Snippet
```bash
curl http://localhost:8000/widgets/1/snippet \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 4. Open the Demo Page
Open `demo/customer_site.html` in your browser (from a different origin, e.g. `file://` or a second local port). The widget will render automatically!

### 5. View Dashboard
```bash
# List submissions
curl http://localhost:8000/dashboard/widgets/1/submissions \
  -H "Authorization: Bearer YOUR_TOKEN"

# Get stats
curl http://localhost:8000/dashboard/widgets/1/stats \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Running Tests

```bash
pytest tests/ -v
```

## API Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/auth/register` | No | Register a new user |
| `POST` | `/auth/login` | No | Login, get JWT token |
| `POST` | `/widgets/` | Yes | Create a widget |
| `GET` | `/widgets/` | Yes | List your widgets |
| `GET` | `/widgets/{id}` | Yes | Get a widget |
| `PUT` | `/widgets/{id}` | Yes | Update a widget |
| `DELETE` | `/widgets/{id}` | Yes | Delete a widget |
| `GET` | `/widgets/{id}/snippet` | Yes | Get embed snippet |
| `GET` | `/embed/widget.js` | No | Serve embed script (cached) |
| `GET` | `/embed/{id}/config` | No | Serve widget config (cached, CORS) |
| `POST` | `/submissions/` | No | Submit data (public, CORS) |
| `GET` | `/dashboard/widgets/{id}/submissions` | Yes | List submissions |
| `GET` | `/dashboard/widgets/{id}/stats` | Yes | Get widget stats |

## Project Structure

```
├── main.py                          # FastAPI app entry point
├── requirements.txt
├── app/
│   ├── database.py                  # SQLite setup & schema
│   ├── models.py                    # Pydantic schemas
│   ├── auth.py                      # JWT auth & password hashing
│   ├── routers/
│   │   ├── auth_router.py           # /auth/* endpoints
│   │   ├── widgets.py               # /widgets/* CRUD endpoints
│   │   ├── embed.py                 # /embed/* config delivery
│   │   ├── submissions.py           # /submissions/* public endpoint
│   │   └── dashboard.py             # /dashboard/* stats & list
│   ├── middleware/
│   │   ├── rate_limiter.py          # Sliding window rate limiter
│   │   └── spam_filter.py           # Honeypot + bot speed + heuristic
│   └── services/
│       ├── enrichment.py            # IP→Geo 3-provider fallback chain
│       └── side_effects.py          # Safe email/webhook side effects
├── static/
│   └── widget.js                    # Embeddable widget script
├── demo/
│   └── customer_site.html           # Fake customer site for demo
└── tests/
    ├── conftest.py                  # Shared fixtures
    ├── test_cors.py                 # CORS preflight tests
    ├── test_validation.py           # Input validation tests
    ├── test_rate_limiter.py         # Rate limiting burst test
    ├── test_enrichment.py           # Fallback chain tests
    └── test_side_effects.py         # Safe side effect tests
```
