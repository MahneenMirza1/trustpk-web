# TrustPK

AI-Powered Citizen Digital Assistant for Government Awareness, Education, and Cybersecurity.

## Project Overview

TrustPK is a unified web platform for Pakistani citizens. It will bring together trusted information and assistance across:

- Government schemes and programs
- Government jobs and opportunities
- International and national scholarships
- University admissions and accreditation
- Phishing / fake website detection
- Fake news verification
- AI chatbot assistance
- Smart notifications
- User authentication and profiles
- Admin management

Implemented so far: universities, government jobs, government schemes, scholarships, and user authentication with roles. The other items above are planned.

## Technology Stack

| Layer | Stack |
| --- | --- |
| Frontend | Next.js + TypeScript + Tailwind CSS |
| Backend | FastAPI + Python |
| Database | PostgreSQL + pgvector |
| Infrastructure | Docker + Docker Compose |
| API testing | Postman (recommended) |

## Project Structure

```text
trustpk-web/
├── backend/           # FastAPI: app/{api,core,db,models,schemas,services,data}, tests/
├── frontend/          # Next.js App Router: app/, components/, hooks/, services/, types/, lib/
├── database/
│   ├── init/          # PostgreSQL init scripts (enables pgvector)
│   └── legacy/        # old SQL and reference data, not run automatically
├── docs/              # Architecture documentation
├── docker-compose.yml
├── .env.example
└── README.md
```

See [docs/architecture.md](docs/architecture.md) for the full layout and conventions.

**Universities data.** On a new database the backend loads the university dataset automatically
(`backend/app/data/universities_seed.py`, `programs_seed.py`). To re-apply it to an existing database
(existing records are updated, never deleted):

```bash
docker compose exec backend python -m app.services.universities.seed
```

## Running the Project

1. Copy environment template and adjust values if needed:

```bash
cp .env.example .env
```

2. Start all services:

```bash
docker compose up --build
```

3. Open the apps:

| Service | URL |
| --- | --- |
| Frontend | http://localhost:3000 |
| Backend | http://localhost:8000 |
| API docs (Swagger) | http://localhost:8000/docs |
| Database | localhost:25432 |

> Note: Host PostgreSQL port defaults to **25432** so it does not conflict with local PostgreSQL on `5432` or an existing TrustPK Postgres container on `15432`. Inside Docker, services still connect to `db:5432`.

Stop services (keeps the database volume):

```bash
docker compose down
```

Do **not** use `docker compose down -v` unless you intentionally want to delete database data.

## Environment Variables

See `.env.example` for the full list. Important variables:

- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_PORT`
- `DATABASE_URL` (backend → PostgreSQL; use host `db` inside Compose)
- `BACKEND_PORT`, `FRONTEND_PORT`, `FRONTEND_URL`
- `NEXT_PUBLIC_API_URL` (browser → backend)
- `ENVIRONMENT`

Never commit `.env` or real secrets.

## Health Endpoints

- `GET /` → `{ "message": "TrustPK API is running" }`
- `GET /api/health` → `{ "status": "healthy", "service": "TrustPK API" }`
- `GET /api/health/db` → `{ "status": "healthy", "database": "connected" }`

## API Documentation

FastAPI interactive docs are available at:

http://localhost:8000/docs

## Authentication & Roles

Email/password accounts with email OTP verification, password recovery, and two roles: **User**
(public signup) and **Admin** (created on the server only). Sessions use HttpOnly cookies with CSRF
protection, and the backend enforces every permission. Full details: [docs/authentication.md](docs/authentication.md).

| Page | URL |
| --- | --- |
| Sign up / log in | http://localhost:3000/signup · http://localhost:3000/login |
| User dashboard / profile | http://localhost:3000/dashboard · http://localhost:3000/profile |
| Admin login / console | http://localhost:3000/admin/login · http://localhost:3000/admin |

**Setup.**

1. Set `SECRET_KEY` in `.env` (required in production).
2. For real emails, set `EMAIL_BACKEND=smtp` and the `SMTP_*` values. Until then, codes appear in
   `docker compose logs backend` under `[DEV EMAIL]`.
3. Create an administrator:

```bash
docker compose exec backend python -m app.services.auth.create_admin --email you@example.com --name "Your Name"
```

## Government Schemes Module

Federal and regional (Punjab, Sindh, KP, Balochistan, ICT, AJK, GB) schemes with region → district → city
filtering, a transparent eligibility engine, weekly verification of official portals, and an admin panel.

| Page | URL |
| --- | --- |
| Schemes dashboard | http://localhost:3000/schemes |
| Scheme detail | http://localhost:3000/schemes/benazir-kafaalat |
| Admin panel | http://localhost:3000/admin |

**Setup.** Nothing extra is needed: tables are created and the verified seed dataset
(`backend/app/data/schemes_seed.py`) is loaded automatically on backend startup. Seeding only inserts missing
records, so admin edits survive restarts. The admin panel needs an administrator account (see
**Authentication & Roles**). Optional settings:

```bash
ADMIN_API_TOKEN=<long random string>      # optional: X-Admin-Token for scripts
ENABLE_SCHEME_SCHEDULER=true              # weekly verification agent
SCHEME_UPDATE_INTERVAL_DAYS=7
```

**Data policy.** Every scheme links to an HTTPS government (`.gov.pk`, `.gop.pk`, `.gos.pk`, `.gob.pk`, `.gkp.pk`)
or statutory-body domain. Records whose details were read from the official page are marked verified, with the
source and date in `verification_notes`. Records whose portal exists but whose details could not be read are stored
as **Verification Pending**, with no benefits or eligibility filled in, and appear in the admin review queue.
No dates are ever guessed.

**Statuses.** Program status (Active / Suspended / Expired / Verification Pending) is separate from application
status (Open / Closed / Rolling / Unknown). A passed closing date closes the application window only. A program is
marked Expired only when a verified expiry date passes.

**Eligibility.** `POST /api/schemes/{slug}/eligibility` and `POST /api/schemes/recommendations` evaluate a
citizen profile against each scheme's `eligibility_rules` and return a checklist:
Eligible / Potentially Eligible / Not Eligible / Insufficient Information. The profile lives in the browser's
localStorage and is never stored on the server.

**Weekly verification agent** (`backend/app/services/schemes/monitor.py`). Honours robots.txt and rate-limits each
host. It detects unreachable pages, off-domain redirects, hijacked/defaced content, and page changes (including
deadline/status wording). It also discovers new programmes on official listing pages. Uncertain findings go to the
admin review queue; scheme facts are never rewritten automatically. Admins can trigger a run from the
**Update history** tab.

**Tests.**

```bash
cd backend
python -m venv .venv && .venv/Scripts/pip install -r requirements-dev.txt   # Linux/macOS: .venv/bin/pip
.venv/Scripts/python -m pytest      # uses in-memory SQLite; no database needed
```

## Scholarships Module

National and international scholarships (Bachelor's → Postdoc) with semantic matching, an explainable
eligibility checker, deadline tracking, and an admin approval pipeline.

| Page | URL |
| --- | --- |
| Dashboard (Discover / For You / Saved & Tracking / Calendar) | http://localhost:3000/scholarships |
| Detail page | http://localhost:3000/scholarships/fulbright-pakistan-degree |
| Admin (switch to "Scholarships") | http://localhost:3000/admin |

**Setup.** Nothing extra is needed. Tables, the pgvector HNSW index and the verified seed dataset
(`backend/app/data/scholarships_seed.py`) are created on startup, and embeddings are computed in the background.
The embedding model (`BAAI/bge-small-en-v1.5`, via `fastembed`) is downloaded once at image build time and runs
locally on CPU, so no API key is needed and no student data leaves the server. Optional settings:

```bash
ENABLE_SCHOLARSHIP_SCHEDULER=true
SCHOLARSHIP_UPDATE_INTERVAL_DAYS=7
EMBEDDING_BACKEND=fastembed     # or "hashing" (deterministic fallback; used automatically if the model can't load)
```

**How matching works.** Each scholarship's name, provider, fields and description are embedded into a `vector(384)`
column. A student profile (field, interests, goals, achievements, desired degree, countries) is embedded and compared
with pgvector cosine distance. Relevance is the stronger of whole-document similarity and best listed-field similarity,
with a field taxonomy recognising related terms (Zoology ↔ Genetics ↔ Biotechnology ↔ Life Sciences). Ranking also
weighs eligibility, the application window, preferred countries and funding.
**Qualification decisions are rule-based only** (`services/scholarships/eligibility.py`): CGPA/percentage, prior
education, age (per degree level), IELTS/TOEFL/GRE, work and research experience, nationality, province and financial
need. Semantic similarity alone never rejects anyone. A weak field match becomes "confirm with provider".

**Statuses.** Programme status (Active / Expired = discontinued / Verification Pending) is separate from application
status (Open / Upcoming / Closed / Unknown). A passed verified deadline closes the window automatically; the programme
stays Active.

**Alerts & tracking.** Saved scholarships, Interested/Planning/Applying/Submitted tracking, 30/15/7/3-day reminders
and the student profile live in the browser's localStorage. The project has no user accounts or email service yet,
so notifications are in-app only.

**Weekly collector** (`services/scholarships/collector.py`). Checks every official page (robots.txt, rate-limited)
for broken or hijacked links and content/deadline changes, applies date rules, and discovers programmes from the EU
Erasmus Mundus catalogue and the HEC listing into the **Discovered** queue. Nothing is published until an admin
approves it. Approved items are published as Verification Pending.

**Tests.** `cd backend && .venv/Scripts/python -m pytest` runs the suite on SQLite with the fallback embedder.
To check matching accuracy with the real model, run the same suite inside the backend image:

```bash
docker run --rm -v "$PWD/backend:/src" -w /src trustpk-web-backend sh -c "pip install -q pytest && python -m pytest"
```

## Architecture

See [docs/architecture.md](docs/architecture.md) for the runtime, repository layout, conventions and planned modules.
