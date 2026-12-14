# Integration Plan

## Backend
- Project folder: `services/{customer,account,ledger,transfer,history,notification,operations}`
- Run: `docker compose up --build`
- Ports: 8001-8007 via host
- Health endpoints: `/health/live`, `/health/ready`
- Build: Dockerfile in each service

## Frontend
- Project folder: `services/web`
- Build: `npm --prefix services/web run build`
- Dev: `npm --prefix services/web run dev`
- API seam: nginx routes and browser calls `/api/{accounts,transfers,transactions,operations}`
- Mock files: none; UI loads live compose API routes

## API routes
- `GET /customers`, `GET /accounts`, `GET /health/live`, `GET /health/ready`
- `POST /internal/postings` (ledger)
- `POST /transfers` with `Idempotency-Key`; `GET /transfers/{transfer_id}`
- `GET /transactions`
- `GET /notifications`
- `GET /operations/status`, `GET /operations/summary`

## Database
- PostgreSQL; schemas `ledger`, `transfer`, `history`
- Migration: `migrations/001_schemas.sql`
- Connection env: `DATABASE_URL`
- Explicit: no seed customer PII and no seed data; only clear synthetic demo balances are created by ledger startup.

## Shared types
- No shared package yet; frontend and backend define API shapes locally.

## Services
- Essential: customer, account, ledger, transfer, history, notification, web
- Enhancement/local-only: Keycloak, Argo CD, and GH Actions scanners
