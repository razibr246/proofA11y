# ProofA11y — API, Testing, SRS, Database & Deployment Index

- **API Contract (`docs/API.md`)**: Versioned REST under `/api/v1/*`:
  - `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`
  - `POST /api/v1/scans`, `GET /api/v1/scans`, `GET /api/v1/scans/{id}`, `GET /api/v1/scans/{id}/stream` (SSE)
  - `POST /api/v1/scans/{id}/cancel`, `POST /api/v1/scans/{id}/test-rollback` (judge-clickable faulty-patch rollback demo)
  - `GET /api/v1/scans/{id}/evidence`, `GET /api/v1/scans/{id}/evidence/pdf`, `GET /api/v1/scans/{id}/evidence/earl`
  - `POST /api/v1/solve/oklch` (deterministic dual WCAG 2.1 AA + APCA Lc solver endpoint)
  - `GET /api/v1/approvals`, `POST /api/v1/approvals/{id}/decision` (Idempotency-Key required)
  - `GET /api/v1/org/dashboard`, `GET /api/v1/admin/telemetry` (`is_superadmin = TRUE` only)
  - `GET /healthz`, `GET /readyz`
- **Database**: `database/migrations/0001_initial.sql` (PostgreSQL 18 + pgvector >= 0.8.7 + RLS).
- **Testing**: `pytest tests/unit tests/api tests/benchmark`, `pnpm test` (`vitest` + `vitest-axe`), Playwright desktop/320px E2E.
- **Deployment**: Vercel (`apps/web`) + Render (`render.yaml` for API, isolated Worker, PG18, Redis) or `docker-compose.yml`.
