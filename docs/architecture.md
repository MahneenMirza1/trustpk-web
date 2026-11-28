# TrustPK Architecture

## Runtime

```text
Browser
   │  http://localhost:3000
   ▼
Next.js 15 frontend (App Router, React 19, Tailwind)        ── calls NEXT_PUBLIC_API_URL ──┐
                                                                                          ▼
                                              FastAPI backend (SQLAlchemy 2, Pydantic 2)  :8000
                                                 ├─ background jobs: job scrapers (12h),
                                                 │  scheme verifier (weekly), scholarship collector (weekly)
                                                 ▼
                                              PostgreSQL 15 + pgvector  (host :25432 → container :5432)
```

| Service | Container | Notes |
| --- | --- | --- |
| `frontend` | `trustpk3-frontend` | Standalone Next.js build. The API URL is baked in at build time. |
| `backend` | `trustpk3-backend` | Creates tables and loads seed data on startup. Bundles the local embedding model. |
| `db` | `trustpk3-postgres` | Data persists in the `trustpk_pgdata` volume. |

## Repository layout

```text
trustpk-web/
├── backend/
│   ├── app/
│   │   ├── main.py              # app factory: CORS, routers, startup (tables, seeds, schedulers)
│   │   ├── api/
│   │   │   ├── deps.py          # auth dependencies: require_user, require_admin, CSRF check
│   │   │   └── routes/          # thin HTTP layer: <module>.py (public) and admin_<module>.py (admin)
│   │   ├── core/                # settings (config.py), TLS context + bundled CA intermediates
│   │   ├── db/database.py       # engine, session, declarative Base
│   │   ├── models/              # SQLAlchemy ORM tables
│   │   ├── schemas/             # Pydantic request/response models
│   │   ├── services/            # business logic, one package per module
│   │   │   ├── common.py        # shared helpers: slugify, pagination, change logs, single manual run
│   │   │   ├── jobs/            # catalog (search, sources, sync), scrapers/, sync_service, eligibility
│   │   │   ├── schemes/         # catalog, admin, eligibility, status rules, URL validation, monitor, seed
│   │   │   ├── scholarships/    # catalog, admin, eligibility, embeddings, matching, collector, seed
│   │   │   ├── universities/    # catalog, search, cards, merit, assistant (Q&A), seed
│   │   │   ├── auth/            # passwords, sessions, OTP email, rate limits, flows, admin CLI
│   │   │   └── scheduler.py     # background loops for all modules
│   │   └── data/                # static reference and seed datasets (no logic)
│   └── tests/                   # pytest; runs on in-memory SQLite
├── frontend/
│   ├── app/                     # routes (App Router): one folder per page
│   ├── components/
│   │   ├── common/              # shared UI primitives (Button, Card, Badge, ...)
│   │   ├── layout/              # Navbar, Footer
│   │   ├── home/ jobs/ schemes/ scholarships/ universities/   # feature components
│   │   ├── auth/                # AuthProvider, RequireAuth, login/signup/OTP forms, account panels
│   │   └── splash/              # splash screen
│   ├── hooks/                   # data-fetching and browser-storage hooks
│   ├── services/                # typed API clients (api.ts = fetch wrapper)
│   ├── types/                   # TypeScript types per module
│   └── lib/                     # site config, URL-query helpers
├── database/
│   ├── init/                    # run by PostgreSQL on a new volume (enables pgvector)
│   └── legacy/                  # old SQL and reference data, not run (see its README)
├── docs/
└── docker-compose.yml
```

## Conventions

- **Layering (backend):** `routes` only declare endpoints (parameters, response model, auth) and call one
  service function each. All queries and rules live in `services/<module>/`: `catalog.py` for the public
  read side, `admin.py` for admin operations, plus the module's domain logic. `models`/`schemas` define the
  data. Routes never import from other routes; shared dependencies live in `api/deps.py`.
- **Admin routers** are separate files (`admin_<module>.py`) and require an administrator for every
  endpoint (router-level `require_admin`).
- **One name per module everywhere:** `jobs`, `schemes`, `scholarships` and `universities` are used for the
  route, the router, the service package and the frontend component folder.
- **Data vs. logic:** seed datasets live in `app/data/`; the code that loads them lives in
  `services/<module>/seed.py`. Seeding is idempotent and runs on startup.
- **Frontend data flow:** `app/<route>/page.tsx` → `hooks/` → `services/<module>Api.ts` → backend.
  Pages compose components from `components/<module>/` and `components/common/`.

## Data and verification principles

- Facts come only from official sources. Links are checked against government or official-domain
  allowlists, and nothing is guessed.
- Programme status and application-window status are separate. Date rules only act on verified dates.
- Automated checks never rewrite facts. Uncertain findings go to the admin review queue.
- Citizen and student eligibility profiles stay in browser localStorage and are never stored on the server.
  Account data (name, email, hashed password) is stored only for registered users.

## Authentication

Session cookies, email OTP, User/Admin roles. See [authentication.md](authentication.md) for the workflows,
schema, endpoints, security controls and settings.

## Planned (not implemented yet)

Website/phishing verification, fake-news verification, an LLM-based assistant (`/ai`), and notifications.
