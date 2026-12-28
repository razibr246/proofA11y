# ProofA11y — VentureForge Devpost Submission Pack

**Hackathon:** VentureForge: Winter Break Startup Challenge  
**Deadline:** January 4, 2027 @ 7:00 AM GMT+6  
**Track:** Community and Social Good  
**Project Name:** ProofA11y — Browser-Verified, Zero-Overlay Web Accessibility Remediation  

---

## One-Sentence Pitch (Required)
> ProofA11y helps local shops, nonprofits, and small public websites fix real web accessibility barriers directly in their source code—verified inside a real browser with brand-preserving OKLCH color math and zero risky overlay widgets.

---

## Ready-to-Paste Devpost Project Description

### Track
**Community and Social Good**

### The Problem (25% Evidence Weight)
- **95.9%** of the top 1 million home pages fail WCAG 2 checks in 2026, averaging **56.1 errors per page** (+10.1% YoY, WebAIM Million 2026).
- **1.3 billion people** (16% globally) live with significant disabilities (WHO).
- **~6,176 projected U.S. ADA digital accessibility lawsuits** in 2026; 64% of 2025 defendants earned under $25M in revenue.
- **Incumbent shortcut failed:** The FTC finalized a **$1M consent order against accessiBe** (business refund claims opened Dec 17, 2026), and security researchers disclosed a **WebRTC card skimmer in UserWay's `widget.js` loader** on Dec 17, 2026 (PCI DSS v4.0.1 Req. 6.4.3/11.6.1 risk).
- **Regulatory deadlines:** U.S. DOJ ADA Title II WCAG 2.1 AA deadline hits **April 26, 2027** (≥50k population); Bangladesh's May 2025 e-Gov WCAG 2.1 audit logged **8,838 error-labelled indicator counts**.

### What ProofA11y Does (30% Working Product Weight)
ProofA11y replaces risky third-party JavaScript overlays with a **closed-loop, browser-verified remediation platform**:
1. **4-Layer Sandboxed Playwright Chromium Probe:** Audits DOM contrast/structure, live Tab keyboard traps & focus occlusion, 320px mobile reflow overflow, touch targets (<24×24px), and third-party overlay script risk.
2. **Deterministic OKLCH Dual Contrast Solver:** Locks brand hue in OKLCH space to satisfy **both** WCAG 2.1 AA (≥4.5:1) and **Perceptual Contrast Lc (APCA candidate method in public beta, |Lc| ≥ 60)** in under 1ms at **$0 LLM token cost** (e.g., `#ff7a45/#ffffff → #cd4d0a`, `WCAG 4.5:1`, `Lc 70.3`).
3. **Hybrid Advanced WCAG-RAG + Selective AI Adapter:** Okapi BM25 + character-trigram cosine similarity fused with Reciprocal Rank Fusion (`k=60`) over W3C WCAG 2.2 Techniques, invisible-Unicode prompt-injection sanitization, deterministic patch allowlist, and optional server-side `gemini-2.5-flash` routing.
4. **Monotonic Shadow-Browser Verification Gate:** Injects every candidate patch into a fresh Chromium context and mathematically rejects any regression or layout shift (`Accept ⇔ resolved ∧ new_violations == 0 ∧ cls_delta ≤ 0.05`). Includes a live judge-clickable **"Test Rollback Against Faulty Patch"** button.
5. **Dual Export + Honest Evidence Bundles:** Interactive Before/After drag slider, `Diff / CSS / Shopify / WordPress / AI fix_prompt` tabs, one-click `.css` & `.csv` exports, **Voice / Audio Mode** (Web Speech API), **EN | বাংলা** toggle, FTC-safe Accessibility Progress Statement generator, and **SHA-256 signed PDF + W3C EARL JSON-LD** evidence bundles with embedded screenshots.

### Honest Coverage Disclosure
Automated accessibility testing detects roughly **30%–57%** of WCAG issues by volume (static rule floor), supplemented by ProofA11y's dynamic runtime probes while never reaching 100%. ProofA11y **never claims "100% WCAG or ADA compliant"** and pairs every report with a guided 15-minute manual NVDA/VoiceOver checklist.

### Verified Test Results
- **Backend & Benchmark (`pytest`):** **49/49 passing** (OKLCH 20 pairs, SSRF blocking, prompt-injection defense, Hybrid RRF RAG, SHA-256 evidence integrity, Auth/RBAC, and live Playwright Chromium benchmark + rollback gate).
- **Frontend (`vitest` + `next build`):** **2/2 passing**, clean TypeScript production build, **`0px` horizontal overflow at `320×568`**, **0 JS console errors**.
- **Live Demo Target Audits:** Bakery Storefront (`15 → 7`, `-53%`, `UserWay` overlay detected, faulty patch rejected with `11` regressions); Bilingual BN/EN Nonprofit Portal (`13 → 4`, `-69%`, faulty patch rejected with `7` regressions).

### Demo Accounts for Judges (Password: `DemoPassword123!`)
| Role & Plan | Workspace | Email |
|---|---|---|
| `OWNER · STARTER` | Crumb & Honey Bakery | `maya@crumbandhoney.demo` |
| `EDITOR · FREE` | Shanti Civic & Education Trust | `rafiq@shanticivic.demo` |
| `ADMIN · AGENCY` | PixelCraft Web Agency | `tariq@pixelcraft.demo` |
| `VIEWER · GROWTH` | Oakridge Town Portal | `elena@townportal.demo` |
| `SUPERADMIN · AGENCY` | ProofA11y Labs HQ | `admin@proofa11y.demo` |

### Tools, AI, and Outside Work Attribution (Required)
- **Frameworks & Libraries:** Next.js 15, React 19, TypeScript, Tailwind CSS v4, Lucide Icons, FastAPI, SQLAlchemy 2.0 Async, Pydantic v2, Argon2id (`argon2-cffi`), PyJWT, ReportLab, Playwright Chromium, `httpx`, `vitest`, `pytest`.
- **Standards & Open-Source Credits:** W3C WCAG 2.2 / WAI-ARIA APG, W3C EARL 1.0, `axe-core` (MPL-2.0, optional local vendor hook), Myndex APCA 0.0.98G-4g base contrast equation (labeled strictly as *"Perceptual Contrast Lc (APCA candidate method in public beta)"*).
- **AI Tools Used During Build:** Built and verified with Antigravity AI coding assistant; optional server-side `gemini-2.5-flash` adapter wired via `.env` (`GOOGLE_API_KEY`).
- **Team Contributions:** Solo founder — Razib Miah (problem research, product strategy, architecture, testing, live QA, business brief, and pitch video).

---

## Pre-Submission Checklist (Before Jan 4, 2027 @ 7:00 AM GMT+6)
- [x] Working full-stack product verified live (49/49 pytest, 2/2 vitest, 0 console errors, `0px` mobile overflow)
- [x] One-Page Business Brief PDF generated (`docs/ProofA11y_VentureForge_Business_Brief.pdf`)
- [x] Demo accounts seeded & verified (5/5 RBAC roles)
- [ ] Deploy public HTTPS URL (Vercel for `apps/web` + Render/Fly for `apps/api` using `render.yaml`)
- [ ] Record ≤3-minute 1080p demo video showing problem, live Bakery scan, Before/After slider, Rollback Gate, Voice Mode, and SHA-256 PDF
- [ ] Paste description + upload PDF + add live URL & video on Devpost and submit early!
