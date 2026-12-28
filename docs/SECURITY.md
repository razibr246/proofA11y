# ProofA11y — Security & Threat Model

Mapped to OWASP Top 10:2025, OWASP LLM Top 10:2025, and OWASP Agentic Top 10 (2026):

| Threat | Control |
|---|---|
| SSRF & DNS Rebinding | `apps/worker/ssrf_guard.py` resolves DNS at connect time and blocks RFC1918, loopback, link-local (`169.254.169.254`), multicast, and IPv6 ULA on initial URL and every redirect hop/sub-request. |
| Indirect Prompt Injection | Strips invisible Unicode tag characters (`U+E0000`–`U+E007F`), wraps untrusted DOM snippets in explicit XML delimiters, and enforces a deterministic AST/HTML patch allowlist rejecting `<script>`, `javascript:`, `on*` handlers, and external URLs. |
| Excessive Agency & Runaway Spend | Write tool (`open_github_pr`) is hard-gated on DB `approval_requests.state == 'APPROVED'`. Hard caps: `max_agent_steps=12`, `max_scan_llm_budget_usd=0.25`, emergency kill switch. |
| Auth Bypass / Broken Access Control | Argon2id password hashing, `HttpOnly` `Secure` `SameSite=Lax` JWT cookies, server-side FastAPI RBAC on every route, PostgreSQL RLS policies on tenant tables. |
| Human-Agent Trust Exploitation | Zero "100% ADA/WCAG compliant" claims. Permanent honest coverage notice (~30%–57% static floor + dynamic probes) and guided manual screen-reader checklist. |
