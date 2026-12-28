# ProofA11y

Browser-verified, zero-overlay web accessibility remediation platform built for local shops, nonprofits, small public institutions, and independent web agencies.

> **Honest Coverage Notice:** Automated accessibility testing detects roughly **30%–57%** of WCAG issues by volume (static rule floor), supplemented here by dynamic keyboard, focus-occlusion, 320px reflow, and overlay-script runtime probes. Automated verification never reaches 100%; every ProofA11y evidence bundle pairs automated proof with a guided manual screen-reader checklist. ProofA11y never claims "100% WCAG/ADA compliant".

## Architecture

- **`apps/web/`**: Next.js App Router + React + TypeScript + Tailwind CSS v4 (`@theme` OKLCH tokens calibrated to `|Lc| >= 75` body contrast)
- **`apps/api/`**: FastAPI modular monolith (`SQLAlchemy 2.0 Async`, `Alembic`, `Pydantic v2`, Argon2id + JWT `HttpOnly` auth, RBAC, SSE streaming, OKLCH solver, selective AI/RAG pipeline, SHA-256 PDF + EARL JSON-LD evidence bundler)
- **`apps/worker/`**: Isolated Playwright + axe-core 4-layer runtime auditor, DNS-rebinding SSRF guard, and monotonic shadow-browser verification gate
- **`apps/demo-targets/`**: Two live, deliberately broken HTML/CSS demo sites audited by the real Playwright Chromium worker:
  - `bakery/` — Local Bakery Shopify-style storefront with mock third-party overlay script
  - `nonprofit/` — Bilingual Bengali/English (`lang="bn"` / `lang="en"`) community nonprofit portal
- **`ai/prompts/`**: Version-controlled YAML prompt specifications (`alt_text_v1.yaml`, `aria_repair_v1.yaml`, `source_map_v1.yaml`)
- **`ai/corpus/`**: Curated W3C WCAG 2.2 Techniques + WAI-ARIA APG JSONL corpus for hybrid BM25 + pgvector RRF search
- **`database/migrations/`**: PostgreSQL 18 + pgvector >= 0.8.7 DDL with HNSW/GIN indexes and Row-Level Security (RLS)
- **`tests/`**: Unit/security tests (`pytest`), 10-fixture ground-truth seeded benchmark, and frontend/E2E tests
- **`docs/`**: PRD, SRS, Architecture, Database, API, Security, Testing, Deployment, and Business Brief

## Quick Start (Local Development)

### 1. Environment
```bash
cp .env.example .env
```

### 2. Backend & Worker (Python via `uv`)
```bash
uv venv
source .venv/bin/activate
uv pip install -e "apps/api[dev]"
playwright install chromium  # skipped if already cached
```

Start the API server:
```bash
uvicorn apps.api.main:app --reload --port 8000
```

### 3. Production Docker Stack (PostgreSQL 18 + pgvector 0.8.7 + Redis 7.4)
```bash
docker compose up --build
```

### 4. Frontend (`apps/web`)
```bash
cd apps/web
pnpm install
pnpm dev
```

Open `http://localhost:3000`.

### 5. Verification & Tests
```bash
pytest tests/unit tests/api tests/benchmark
cd apps/web && pnpm test
```

## Attribution & Credits

- [axe-core](https://github.com/dequelabs/axe-core) (MPL-2.0)
- [Playwright](https://playwright.dev/) (Apache-2.0)
- APCA 0.0.98G-4g base contrast equation (Myndex Research / W3C-Myndex public beta terminology: labeled strictly as *"Perceptual Contrast Lc (APCA candidate method in public beta)"*)
- FastAPI, SQLAlchemy, Alembic, Pydantic, Next.js, Tailwind CSS, LangGraph

## License

MIT — see [LICENSE](LICENSE).
