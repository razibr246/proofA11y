# ProofA11y — System Architecture

Two-Plane Modular Monolith with Isolated Async Sandbox Workers:

1. **Control & Intelligence Plane (`apps/api`)**: FastAPI modular monolith handling Auth (Argon2id + HttpOnly JWT), multi-tenant RBAC, REST + SSE APIs, deterministic OKLCH dual contrast solver, selective LangGraph/PydanticAI orchestration, WCAG-RAG hybrid retrieval, approval state machine, and SHA-256 PDF + EARL JSON-LD evidence bundling.
2. **Untrusted Browser Sandbox Plane (`apps/worker`)**: Headless Playwright Chromium executing 4-layer probes and monotonic shadow-browser verification inside ephemeral contexts with DNS-rebinding SSRF egress filtering and zero DB credentials in production containers.
3. **Client Tier (`apps/web`)**: Next.js App Router + React + TypeScript + Tailwind CSS v4 (`@theme` OKLCH tokens). `proxy.ts` is used solely for UX redirects; all authorization is enforced server-side in FastAPI and PostgreSQL RLS.

## Monotonic Acceptance Rule
A candidate patch `p` is accepted if and only if:
```
Accept(p) <=> (target_resolved == True) AND (new_violations_count == 0) AND (cls_delta <= 0.05)
```
Failed candidates roll back automatically (up to 2 retries) before falling back to `NEEDS_HUMAN_REVIEW`.
