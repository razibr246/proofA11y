"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileCheck2,
  Globe,
  Layers,
  Play,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Store,
} from "lucide-react";
import { API_BASE, createScan, fetchScans, type ScanSummary } from "@/lib/api";
import { OklchWorkbench } from "@/components/OklchWorkbench";
import { RoiCalculator } from "@/components/RoiCalculator";

const DEMO_TARGETS = [
  {
    title: "Local Bakery Storefront (Shopify-style)",
    badge: "Live HTML Demo · Mock Overlay",
    icon: Store,
    tags: ["UserWay Mock", "#ff7a45 Contrast", "320px Overflow", "18px Target"],
    description:
      "Deliberately includes an inert mock UserWay overlay marker, low-contrast coral button, unlabeled input, empty cart button, 18px touch target, removed focus outline, and 320px overflow.",
    url: `${API_BASE}/demo-targets/bakery/index.html`,
  },
  {
    title: "Shanti Civic & Education Trust (BN/EN)",
    badge: "Live HTML Demo · Bilingual",
    icon: Globe,
    tags: ["Missing lang", "BN/EN Portal", "Unlabeled Form", "Empty Icon Button"],
    description:
      "Bilingual Bengali/English nonprofit portal missing <html> lang, low-contrast emerald link, unlabeled volunteer form, empty icon button, missing alt text, and 320px horizontal overflow.",
    url: `${API_BASE}/demo-targets/nonprofit/index.html`,
  },
];

const PIPELINE_STEPS = [
  { step: "01", title: "4-Layer Probe", desc: "Playwright Chromium DOM, Tab focus/occlusion, 320px reflow & overlay risk scan.", icon: Layers },
  { step: "02", title: "OKLCH + RAG", desc: "Zero-token hue-locked contrast math plus selective W3C WCAG 2.2 repair.", icon: Sparkles },
  { step: "03", title: "Shadow Gate", desc: "Fresh Chromium re-audit strictly rejects any regression or layout shift.", icon: ShieldCheck },
  { step: "04", title: "Proof & PR", desc: "Copy-paste CMS bundle, gated GitHub PR, & SHA-256 EARL/PDF evidence.", icon: FileCheck2 },
];

export default function HomePage() {
  const router = useRouter();
  const [urlInput, setUrlInput] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [recentScans, setRecentScans] = useState<ScanSummary[]>([]);
  const [lang, setLang] = useState<"en" | "bn">("en");

  useEffect(() => {
    fetchScans().then(setRecentScans).catch(() => {});
    const saved = window.localStorage.getItem("proofa11y-lang");
    if (saved === "bn" || saved === "en") setLang(saved);
    const handler = (e: Event) => {
      const detail = (e as CustomEvent<"en" | "bn">).detail;
      if (detail === "bn" || detail === "en") setLang(detail);
    };
    window.addEventListener("proofa11y-lang", handler);
    return () => window.removeEventListener("proofa11y-lang", handler);
  }, []);

  async function launchScan(targetUrl: string) {
    setSubmitting(true);
    setError(null);
    try {
      const created = await createScan(targetUrl);
      router.push(`/scans/${created.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start scan");
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-12 px-4 py-8 sm:px-6 sm:py-10">
      {/* Editorial Glass Hero */}
      <section className="glass ambient-grid relative overflow-hidden rounded-[30px] p-8 sm:p-12">
        <div className="max-w-3xl">
          <div className="glass-pill inline-flex items-center gap-2 rounded-full px-3.5 py-1.5 text-xs font-semibold text-[var(--color-ink)]">
            <span className="h-2 w-2 rounded-full bg-emerald-500" aria-hidden="true" />
            <ShieldAlert className="h-3.5 w-3.5 text-[var(--color-warn)]" aria-hidden="true" />
            Zero Overlay Widgets · Browser-Verified Source Fixes
          </div>

          <h1 className="font-display mt-5 text-4xl leading-[1.06] text-[var(--color-ink)] sm:text-6xl">
            {lang === "en" ? (
              <>
                Fix real web accessibility barriers —{" "}
                <span className="font-italic-accent grad-text text-[1.06em]">verified</span> inside Chromium.
              </>
            ) : (
              <>
                ওয়েবসাইটের আসল অ্যাক্সেসিবিলিটি সমস্যা সমাধান করুন —{" "}
                <span className="font-italic-accent grad-text text-[1.06em]">যাচাইকৃত</span> ক্রোমিয়ামে।
              </>
            )}
          </h1>

          <p className="mt-4 max-w-2xl text-base text-[var(--color-ink-muted)] sm:text-lg">
            {lang === "en"
              ? "ProofA11y audits live pages across 4 runtime layers, solves brand contrast in OKLCH space with minimal hue drift, and mathematically blocks regressions before any patch reaches your codebase."
              : "ProofA11y ৪টি রানটাইম লেয়ারে ওয়েবসাইট অডিট করে, OKLCH স্পেসে ব্র্যান্ড কালার ঠিক রেখে কনট্রাস্ট সমাধান করে এবং প্রতিটি প্যাচ শ্যাডো-ব্রাউজারে যাচাই করে রিগ্রেশন আটকে দেয়।"}
          </p>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (urlInput.trim()) launchScan(urlInput.trim());
            }}
            className="mt-7 flex flex-col gap-3 sm:flex-row"
          >
            <label htmlFor="scan-url" className="sr-only">
              Public website URL to audit
            </label>
            <input
              id="scan-url"
              type="url"
              required
              placeholder="https://example.com"
              value={urlInput}
              onChange={(e) => setUrlInput(e.target.value)}
              className="glass flex-1 rounded-full px-5 py-3 text-sm text-[var(--color-ink)] placeholder:text-[var(--color-ink-muted)]"
            />
            <button
              type="submit"
              disabled={submitting}
              className="btn-gloss inline-flex items-center justify-center gap-2 px-6 py-3 text-sm font-semibold"
            >
              <Play className="h-4 w-4" aria-hidden="true" />
              {submitting ? "Launching Chromium..." : "Audit & Verify Fixes"}
            </button>
          </form>

          <div className="mt-5 flex flex-wrap gap-2">
            {["$0.011/page COGS", "WCAG 2.1 AA + APCA Beta", "PCI DSS 6.4.3 Overlay Guard", "SHA-256 EARL Proof"].map((chip) => (
              <span
                key={chip}
                className="glass-pill rounded-full px-3 py-1 font-mono text-[11px] font-medium text-[var(--color-ink-muted)]"
              >
                {chip}
              </span>
            ))}
          </div>

          {error && (
            <p role="alert" className="mt-3 flex items-center gap-2 text-sm text-[var(--color-danger)]">
              <AlertTriangle className="h-4 w-4" aria-hidden="true" />
              {error}
            </p>
          )}
        </div>
      </section>

      {/* 4-Step Closed Loop Cards */}
      <section aria-label="How ProofA11y works" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {PIPELINE_STEPS.map((item) => {
          const Icon = item.icon;
          return (
            <div key={item.step} className="surface-card lift rounded-[22px] p-5">
              <div className="flex items-center justify-between">
                <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--color-brand-soft)] text-[var(--color-brand)]">
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </span>
                <span className="font-mono text-xs font-semibold text-[var(--color-ink-muted)]">
                  {item.step}
                </span>
              </div>
              <h2 className="mt-3.5 text-sm font-bold text-[var(--color-ink)]">{item.title}</h2>
              <p className="mt-1 text-xs leading-relaxed text-[var(--color-ink-muted)]">{item.desc}</p>
            </div>
          );
        })}
      </section>

      {/* Live Demo Targets */}
      <section id="demo-targets" aria-labelledby="demo-heading" className="space-y-4">
        <div>
          <h2 id="demo-heading" className="font-display text-2xl text-[var(--color-ink)] sm:text-3xl">
            One-Click <span className="font-italic-accent grad-text">Live</span> Demo Targets
          </h2>
          <p className="mt-1 text-sm text-[var(--color-ink-muted)]">
            Real HTML pages served by the backend and audited live by Playwright Chromium (never canned mock JSON).
          </p>
        </div>
        <div className="grid gap-5 md:grid-cols-2">
          {DEMO_TARGETS.map((target) => {
            const Icon = target.icon;
            return (
              <article
                key={target.url}
                className="surface-card lift flex flex-col justify-between rounded-[24px] p-6"
              >
                <div>
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-[var(--color-brand-soft)] px-3 py-1 text-xs font-semibold text-[var(--color-brand)]">
                    <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                    {target.badge}
                  </span>
                  <h3 className="mt-3.5 text-lg font-bold text-[var(--color-ink)]">
                    {target.title}
                  </h3>
                  <p className="mt-1.5 text-sm text-[var(--color-ink-muted)]">{target.description}</p>
                  <div className="mt-4 flex flex-wrap gap-1.5">
                    {target.tags.map((tag) => (
                      <span
                        key={tag}
                        className="glass-pill rounded-full px-2.5 py-0.5 font-mono text-[11px] font-medium text-[var(--color-ink-muted)]"
                      >
                        {tag}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="mt-5 flex flex-wrap gap-3">
                  <button
                    type="button"
                    disabled={submitting}
                    onClick={() => launchScan(target.url)}
                    className="btn-gloss inline-flex items-center gap-1.5 px-5 py-2 text-sm font-semibold"
                  >
                    Run Live Audit
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </button>
                  <a
                    href={target.url}
                    target="_blank"
                    rel="noreferrer"
                    title="Opens the raw deliberately broken HTML test site in a new tab"
                    className="glass-pill inline-flex items-center rounded-full px-4 py-2 text-sm font-medium text-[var(--color-ink)] transition hover:scale-[1.02]"
                  >
                    Preview Broken Target
                  </a>
                </div>
              </article>
            );
          })}
        </div>
      </section>

      {/* Interactive OKLCH Solver */}
      <OklchWorkbench />

      {/* Recent Scans (Live DB) */}
      {recentScans.length > 0 && (
        <section aria-labelledby="recent-heading" className="space-y-3">
          <h2 id="recent-heading" className="font-display text-2xl text-[var(--color-ink)]">
            Recent <span className="font-italic-accent grad-text">Audits</span> (Live Database)
          </h2>
          {/* Mobile card layout (zero clipped columns) */}
          <div className="space-y-3 md:hidden">
            {recentScans.map((s) => (
              <div key={s.id} className="surface-card rounded-[20px] p-4 space-y-2.5 text-xs">
                <p className="font-mono break-all text-[var(--color-ink)]">{s.target_url}</p>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1 rounded-full bg-[var(--color-ok-soft)] px-2.5 py-0.5 font-semibold text-[var(--color-ok)]">
                    <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                    {s.status}
                  </span>
                  <span className="text-[var(--color-ink-muted)]">
                    Before <strong className="text-[var(--color-ink)]">{s.before_violation_count}</strong> &rarr; After{" "}
                    <strong className="text-[var(--color-ok)]">{s.after_violation_count ?? "—"}</strong>
                  </span>
                </div>
                <Link
                  href={`/scans/${s.id}`}
                  className="inline-flex items-center gap-1 font-semibold text-[var(--color-brand)] hover:underline"
                >
                  Inspect Audit <ArrowRight className="h-3 w-3" aria-hidden="true" />
                </Link>
              </div>
            ))}
          </div>

          {/* Desktop table layout */}
          <div className="surface-card hidden overflow-x-auto rounded-[24px] md:block">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[var(--color-border-subtle)] bg-[var(--color-surface-subtle)]/70 font-mono text-[11px] uppercase text-[var(--color-ink-muted)]">
                <tr>
                  <th className="px-5 py-3.5">Target</th>
                  <th className="px-5 py-3.5">Status</th>
                  <th className="px-5 py-3.5">Before</th>
                  <th className="px-5 py-3.5">After</th>
                  <th className="px-5 py-3.5">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border-subtle)]">
                {recentScans.map((s) => (
                  <tr key={s.id} className="transition hover:bg-[var(--color-surface-subtle)]/40">
                    <td className="px-5 py-3.5 font-mono text-xs">{s.target_url}</td>
                    <td className="px-5 py-3.5">
                      <span className="inline-flex items-center gap-1 rounded-full bg-[var(--color-ok-soft)] px-2.5 py-0.5 text-xs font-semibold text-[var(--color-ok)]">
                        <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                        {s.status}
                      </span>
                    </td>
                    <td className="px-5 py-3.5">{s.before_violation_count}</td>
                    <td className="px-5 py-3.5 font-semibold text-[var(--color-ok)]">
                      {s.after_violation_count ?? "—"}
                    </td>
                    <td className="px-5 py-3.5">
                      <Link
                        href={`/scans/${s.id}`}
                        className="font-semibold text-[var(--color-brand)] hover:underline"
                      >
                        Inspect
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* Pricing & IRS Section 44 Calculator */}
      <RoiCalculator />
    </div>
  );
}
