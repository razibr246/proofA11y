# ProofA11y — Product Requirements Document (PRD)

## Mission
Make browser-verified, source-level web accessibility effortless and affordable for local shops, nonprofits, small public institutions, and independent web agencies—replacing risky third-party overlay widgets with mathematically and empirically verified code fixes.

## Target Personas
1. **Maya** — Local Shopify/WordPress shop owner needing to remove overlay scripts and apply copy-paste CSS/Liquid fixes.
2. **Rafiq & Elena** — Nonprofit / small-town web coordinators facing April 26, 2027 ADA Title II WCAG 2.1 AA or Bangladesh Inclusive Accessibility Guidelines.
3. **Tariq** — Independent web agency founder managing 5–25 client sites with white-label PDF proof bundles and GitHub PRs.
4. **Amina** — Blind screen-reader and keyboard-only shopper benefiting from real checkout accessibility.

## Scope Matrix
- **P0 (MVP)**: 4-layer Playwright Chromium probe, deterministic OKLCH dual contrast solver (WCAG 2.1 AA + APCA public beta), selective AI/RAG repair with prompt-injection sanitization, monotonic shadow-browser verification gate, interactive before/after inspector, dual patch export (CMS copy-paste + human-approved GitHub PR), SHA-256 signed PDF + EARL JSON-LD evidence bundle, Auth/RBAC, honest coverage ceiling notice.
- **P1 (Months 1–3)**: Weekly scheduled regression monitoring with semantic fingerprinting, Paddle MoR + PortPos BDT checkout.
- **P2 (Months 4–12)**: Agency white-label portal, `@proofa11y/mcp` server, super-admin prompt registry.
- **P3 (Years 2–5)**: Expo SDK 59 mobile companion app, automated screen-reader CI (`guidepup`).

## Honest Coverage Disclosure
ProofA11y permanently discloses that automated checking covers roughly **30%–57%** of WCAG issues by volume (static rule floor), supplemented by dynamic probes while never reaching 100%. Every proof bundle pairs automated proof with a guided manual NVDA/VoiceOver checklist.
