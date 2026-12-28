"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowLeft,
  Check,
  CheckCircle2,
  Copy,
  Download,
  FileJson,
  Monitor,
  ShieldAlert,
  ShieldCheck,
  Smartphone,
  Square,
  Undo2,
  Volume2,
} from "lucide-react";
import {
  absApiUrl,
  fetchScan,
  testAdversarialRollback,
  type ScanDetail,
} from "@/lib/api";
import { BeforeAfterSlider } from "@/components/BeforeAfterSlider";

const STAGES = ["AUDITING", "REPAIRING", "VERIFYING", "COMPLETED"] as const;

export default function ScanDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [scan, setScan] = useState<ScanDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [rollbackResult, setRollbackResult] = useState<{
    demo_label: string;
    faulty_patch_css: string;
    verification: {
      accepted: boolean;
      before_count: number;
      after_count: number;
      new_violations_count: number;
      cls_delta: number;
      reason: string;
    };
  } | null>(null);
  const [rollbackBusy, setRollbackBusy] = useState(false);
  const [exportTab, setExportTab] = useState<"diff" | "css" | "liquid" | "wp" | "prompt">("diff");
  const [viewportMode, setViewportMode] = useState<"desktop" | "mobile">("desktop");
  const [compareMode, setCompareMode] = useState<"slider" | "side">("slider");
  const [filterMode, setFilterMode] = useState<"ALL" | "VERIFIED" | "MANUAL" | "CONTRAST" | "OVERLAY">("ALL");
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [checkedManual, setCheckedManual] = useState<Record<string, boolean>>({});
  const [speakingId, setSpeakingId] = useState<string | null>(null);

  useEffect(() => {
    return () => {
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  function toggleSpeak(key: string, text: string) {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      return;
    }
    const synth = window.speechSynthesis;
    if (speakingId === key) {
      synth.cancel();
      setSpeakingId(null);
      return;
    }
    synth.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.rate = 1.0;
    utter.onend = () => setSpeakingId(null);
    utter.onerror = () => setSpeakingId(null);
    setSpeakingId(key);
    synth.speak(utter);
  }

  useEffect(() => {
    let active = true;
    let timer: ReturnType<typeof setTimeout> | null = null;

    async function poll() {
      try {
        const data = await fetchScan(id);
        if (!active) return;
        setScan(data);
        if (["QUEUED", "AUDITING", "REPAIRING", "VERIFYING"].includes(data.status)) {
          timer = setTimeout(poll, 1000);
        }
      } catch (err) {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load scan");
      }
    }

    poll();
    return () => {
      active = false;
      if (timer) clearTimeout(timer);
    };
  }, [id]);

  async function runRollbackDemo() {
    setRollbackBusy(true);
    try {
      const res = await testAdversarialRollback(id);
      setRollbackResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Rollback test failed");
    } finally {
      setRollbackBusy(false);
    }
  }

  async function copySnippet(vid: string, text: string) {
    await navigator.clipboard.writeText(text);
    setCopiedId(vid);
    setTimeout(() => setCopiedId(null), 1800);
  }

  if (error) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-12">
        <p role="alert" className="rounded-xl border border-[var(--color-danger)] bg-[var(--color-danger-soft)] p-4 text-sm text-[var(--color-danger)]">
          {error}
        </p>
      </div>
    );
  }

  if (!scan) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-12">
        <div className="animate-pulse space-y-4">
          <div className="h-8 w-64 rounded bg-[var(--color-surface-subtle)]" />
          <div className="h-24 w-full rounded-xl bg-[var(--color-surface-subtle)]" />
        </div>
      </div>
    );
  }

  const running = ["QUEUED", "AUDITING", "REPAIRING", "VERIFYING"].includes(scan.status);
  const currentStageIndex = scan.status === "COMPLETED" ? 4 : Math.max(0, STAGES.indexOf(scan.status as (typeof STAGES)[number]));
  const reductionPct =
    scan.before_violation_count > 0 && scan.after_violation_count !== null
      ? Math.round(((scan.before_violation_count - scan.after_violation_count) / scan.before_violation_count) * 100)
      : 0;

  const filteredViolations = scan.violations.filter((v) => {
    if (filterMode === "VERIFIED") return v.status === "PATCHED_VERIFIED";
    if (filterMode === "MANUAL") return v.status === "NEEDS_HUMAN_REVIEW";
    if (filterMode === "CONTRAST") return v.rule_id === "color-contrast";
    if (filterMode === "OVERLAY") return v.source_layer === "OVERLAY_RISK";
    return true;
  });

  const manualDoneCount = scan.guided_manual_checklist.filter((m) => checkedManual[m.id]).length;
  const beforeImg = viewportMode === "desktop" ? scan.before_screenshot_url : scan.before_mobile_screenshot_url;
  const afterImg = viewportMode === "desktop" ? scan.after_screenshot_url : scan.after_mobile_screenshot_url;

  const layerCounts = scan.violations.reduce<Record<string, number>>((acc, v) => {
    acc[v.source_layer] = (acc[v.source_layer] || 0) + 1;
    return acc;
  }, {});
  const maxLayerCount = Math.max(1, ...Object.values(layerCounts));

  function downloadAllCss() {
    if (!scan) return;
    const parts = scan.violations
      .map((v) => v.patches[0]?.css_snippet)
      .filter((s): s is string => Boolean(s && s.trim()));
    const content = [
      `/* ProofA11y Verified CSS Patch Bundle */`,
      `/* Target: ${scan.target_url} */`,
      `/* Scan ID: ${scan.id} */`,
      `/* Note: Automated checks cover ~30%-57% static floor + dynamic probes. Pair with manual checklist. */`,
      ``,
      ...parts,
      ``,
    ].join("\n");
    const blob = new Blob([content], { type: "text/css;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `proofa11y-verified-patches-${scan.id.slice(0, 8)}.css`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function downloadFindingsCsv() {
    if (!scan) return;
    const esc = (v: unknown) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const header = ["Layer", "WCAG_SC", "Rule_ID", "Severity", "Status", "Selector", "Fingerprint", "Impact"];
    const rows = scan.violations.map((v) =>
      [v.source_layer, v.wcag_sc, v.rule_id, v.severity, v.status, v.css_selector, v.semantic_fingerprint, v.impact_summary]
        .map(esc)
        .join(",")
    );
    const csv = [header.join(","), ...rows].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `proofa11y-findings-${scan.id.slice(0, 8)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function screenReaderPreview(ruleId: string, cssSelector: string): { before: string; after: string } | null {
    if (ruleId === "image-alt") return { before: `"graphic, ${cssSelector}" (no description)`, after: `"descriptive alt text announced" (or human-verified)` };
    if (ruleId === "label") return { before: `"edit text" (unlabeled input)`, after: `"Email address, edit text"` };
    if (ruleId === "button-name") return { before: `"button" (purpose unknown)`, after: `"Open shopping cart, button"` };
    if (ruleId === "html-has-lang") return { before: `Default OS synthesizer voice (mispronounces BN/EN)`, after: `Correct BCP 47 language voice selected` };
    if (ruleId === "focus-visible-outline") return { before: `Keyboard user cannot see which link is focused`, after: `2px high-contrast focus ring visible on Tab` };
    return null;
  }

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-8 sm:px-6">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link href="/" className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--color-brand)] hover:underline">
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Back to ProofA11y
          </Link>
          <h1 className="font-display mt-1.5 text-3xl text-[var(--color-ink)]">
            Live Audit &amp; <span className="font-italic-accent grad-text">Verification</span> Workspace
          </h1>
          <p className="mt-0.5 font-mono text-xs text-[var(--color-ink-muted)] break-all">
            {scan.target_url}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full border border-[var(--color-brand)]/30 bg-[var(--color-brand-soft)] px-3 py-1 text-xs font-semibold text-[var(--color-brand)]">
            Status: {scan.status}
          </span>
          {scan.evidence && (
            <>
              <a
                href={absApiUrl(scan.evidence.pdf_url)}
                className="btn-gloss inline-flex items-center gap-1.5 px-4 py-2 text-xs font-semibold"
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                Signed PDF Report
              </a>
              <a
                href={absApiUrl(scan.evidence.earl_url)}
                className="glass-pill inline-flex items-center gap-1.5 rounded-full px-4 py-2 text-xs font-semibold text-[var(--color-ink)]"
              >
                <FileJson className="h-3.5 w-3.5" aria-hidden="true" />
                EARL JSON-LD
              </a>
              <button
                type="button"
                onClick={downloadAllCss}
                className="glass-pill inline-flex items-center gap-1.5 rounded-full px-4 py-2 text-xs font-semibold text-[var(--color-brand)]"
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                All Fixes (.css)
              </button>
              <button
                type="button"
                onClick={downloadFindingsCsv}
                className="glass-pill inline-flex items-center gap-1.5 rounded-full px-4 py-2 text-xs font-semibold text-[var(--color-ink)]"
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                Export CSV
              </button>
              <button
                type="button"
                onClick={() => {
                  const overlayNote =
                    scan.detected_overlays.length > 0
                      ? `Warning: high-risk third-party overlay detected: ${scan.detected_overlays.map((o) => o.vendor).join(", ")}.`
                      : "No third-party overlay scripts detected.";
                  const summaryText =
                    `ProofA11y audit report for ${scan.target_url}. Status: ${scan.status}. ` +
                    `Before fixes: ${scan.before_violation_count} violations. ` +
                    `After shadow-browser verification: ${scan.after_violation_count ?? "pending"} violations. ` +
                    `${overlayNote} ` +
                    `Automated checking covers roughly 30 to 57 percent of WCAG issues plus dynamic probes. Please pair with the manual screen-reader checklist.`;
                  toggleSpeak("summary", summaryText);
                }}
                aria-pressed={speakingId === "summary"}
                className="glass-pill inline-flex items-center gap-1.5 rounded-full px-4 py-2 text-xs font-semibold text-[var(--color-brand)]"
              >
                {speakingId === "summary" ? (
                  <Square className="h-3.5 w-3.5" aria-hidden="true" />
                ) : (
                  <Volume2 className="h-3.5 w-3.5" aria-hidden="true" />
                )}
                {speakingId === "summary" ? "Stop Voice" : "Listen Summary"}
              </button>
            </>
          )}
        </div>
      </div>

      {/* Stage Stepper */}
      <ol aria-label="Pipeline progress" className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[
          ["1. 4-Layer Probe", "AUDITING"],
          ["2. OKLCH & RAG Repair", "REPAIRING"],
          ["3. Shadow Gate Verify", "VERIFYING"],
          ["4. Signed Evidence", "COMPLETED"],
        ].map(([label], idx) => {
          const done = currentStageIndex > idx;
          const active = currentStageIndex === idx && running;
          return (
            <li
              key={label}
              className={`rounded-xl border px-3.5 py-2.5 text-xs font-semibold ${
                done
                  ? "border-emerald-200 bg-[var(--color-ok-soft)] text-[var(--color-ok)]"
                  : active
                  ? "border-[var(--color-brand)] bg-[var(--color-brand-soft)] text-[var(--color-brand)]"
                  : "border-[var(--color-border-subtle)] bg-white text-[var(--color-ink-muted)]"
              }`}
            >
              {done ? "✓ " : active ? "● " : ""}
              {label}
            </li>
          );
        })}
      </ol>

      {/* Overlay Risk Alert Banner + Clean Removal Steps */}
      {scan.detected_overlays.length > 0 && (
        <div
          role="alert"
          className="rounded-2xl border border-[var(--color-danger)] bg-[var(--color-danger-soft)] p-5 shadow-xs space-y-3"
        >
          <div className="flex items-start gap-3">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-[var(--color-danger)]" aria-hidden="true" />
            <div className="space-y-1 text-sm">
              <p className="font-bold text-[var(--color-danger)]">
                High-Risk Third-Party Overlay Script Detected
              </p>
              {scan.detected_overlays.map((ov) => (
                <div key={ov.vendor} className="space-y-2">
                  <p className="text-[var(--color-ink)]">
                    <strong>{ov.vendor}:</strong> {ov.risk}
                  </p>
                  {ov.removal_steps?.length > 0 && (
                    <ol className="list-decimal space-y-1 pl-5 text-xs text-[var(--color-ink-muted)]">
                      {ov.removal_steps.map((step, i) => (
                        <li key={i}>{step}</li>
                      ))}
                    </ol>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Key Metrics Row */}
      <section aria-label="Audit summary metrics" className="grid gap-4 sm:grid-cols-4">
        <div className="rounded-2xl border border-[var(--color-border-subtle)] bg-white p-5 shadow-xs">
          <p className="text-xs font-medium text-[var(--color-ink-muted)]">Before Violations</p>
          <p className="mt-1 text-3xl font-bold text-[var(--color-ink)]">{scan.before_violation_count}</p>
        </div>
        <div className="rounded-2xl border border-[var(--color-border-subtle)] bg-white p-5 shadow-xs">
          <p className="text-xs font-medium text-[var(--color-ink-muted)]">After Shadow Verification</p>
          <div className="mt-1 flex items-baseline gap-2">
            <p className="text-3xl font-bold text-[var(--color-ok)]">
              {scan.after_violation_count ?? "—"}
            </p>
            {reductionPct > 0 && (
              <span className="rounded-full bg-[var(--color-ok-soft)] px-2 py-0.5 text-xs font-semibold text-[var(--color-ok)]">
                -{reductionPct}%
              </span>
            )}
          </div>
        </div>
        <div className="rounded-2xl border border-[var(--color-border-subtle)] bg-white p-5 shadow-xs">
          <p className="text-xs font-medium text-[var(--color-ink-muted)]">320px Mobile Overflow</p>
          <p className="mt-1 text-3xl font-bold text-[var(--color-ink)]">
            {scan.reflow_metrics?.horizontal_overflow ? `${scan.reflow_metrics.scroll_width}px` : "None"}
          </p>
        </div>
        <div className="rounded-2xl border border-[var(--color-border-subtle)] bg-white p-5 shadow-xs">
          <p className="text-xs font-medium text-[var(--color-ink-muted)]">Keyboard Tab Steps</p>
          <p className="mt-1 text-3xl font-bold text-[var(--color-ink)]">
            {scan.keyboard_trace?.steps_sampled ?? 0}
          </p>
        </div>
      </section>

      {/* Findings Breakdown by Probe Layer (Real Computed Counts) */}
      {Object.keys(layerCounts).length > 0 && (
        <section aria-labelledby="breakdown-heading" className="surface-card rounded-[24px] p-5 space-y-3">
          <h2 id="breakdown-heading" className="text-base font-bold text-[var(--color-ink)]">
            4-Layer Violation Breakdown
          </h2>
          <div className="space-y-2.5 text-xs">
            {Object.entries(layerCounts).map(([layer, count]) => (
              <div key={layer} className="space-y-1">
                <div className="flex items-center justify-between font-mono">
                  <span className="font-semibold text-[var(--color-ink)]">{layer}</span>
                  <span className="text-[var(--color-ink-muted)]">{count} finding(s)</span>
                </div>
                <div className="h-2.5 w-full overflow-hidden rounded-full bg-[var(--color-surface-subtle)]">
                  <div
                    className="h-full rounded-full bg-[var(--color-brand)] transition-all"
                    style={{ width: `${Math.round((count / maxLayerCount) * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Judge-Clickable Adversarial Rollback Verification Demo */}
      {scan.status === "COMPLETED" && (
        <section className="rounded-2xl border border-[var(--color-border-subtle)] bg-white p-6 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-base font-bold text-[var(--color-ink)]">
                Monotonic Shadow-Browser Verification Gate Proof
              </h2>
              <p className="text-xs text-[var(--color-ink-muted)]">
                Inject a deliberately broken patch (white-on-white text + 900px overflow) into fresh Chromium and verify automatic rejection &amp; rollback.
              </p>
            </div>
            <button
              type="button"
              onClick={runRollbackDemo}
              disabled={rollbackBusy}
              className="inline-flex items-center gap-2 rounded-lg border border-[var(--color-danger)] bg-[var(--color-danger-soft)] px-4 py-2 text-xs font-semibold text-[var(--color-danger)] hover:bg-red-100 disabled:opacity-60"
            >
              <Undo2 className="h-4 w-4" aria-hidden="true" />
              {rollbackBusy ? "Testing in Chromium..." : "Test Rollback Against Faulty Patch"}
            </button>
          </div>
          {rollbackResult && (
            <div className="mt-4 rounded-xl border border-[var(--color-border-subtle)] bg-[var(--color-surface-subtle)] p-4 text-xs space-y-2">
              <p className="font-semibold text-[var(--color-danger)]">
                Accepted: {String(rollbackResult.verification.accepted)} · New Regressions:{" "}
                {rollbackResult.verification.new_violations_count} · {rollbackResult.verification.reason}
              </p>
              <pre className="overflow-x-auto rounded-lg bg-slate-900 p-3 text-slate-100">
                {rollbackResult.faulty_patch_css}
              </pre>
            </div>
          )}
        </section>
      )}

      {/* Before/After Screenshots with Interactive Slider + Side-by-Side + Desktop/Mobile */}
      {(beforeImg || afterImg) && (
        <section aria-labelledby="visual-heading" className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 id="visual-heading" className="text-lg font-bold tracking-tight text-[var(--color-ink)]">
              Before / After Chromium Preview
            </h2>
            <div className="flex flex-wrap items-center gap-2">
              <div className="flex gap-1 rounded-lg border border-[var(--color-border-subtle)] bg-white p-1 text-xs">
                <button
                  type="button"
                  onClick={() => setCompareMode("slider")}
                  className={`rounded-md px-2.5 py-1 font-semibold ${
                    compareMode === "slider" ? "bg-[var(--color-ink)] text-white" : "text-[var(--color-ink-muted)]"
                  }`}
                >
                  Slider
                </button>
                <button
                  type="button"
                  onClick={() => setCompareMode("side")}
                  className={`rounded-md px-2.5 py-1 font-semibold ${
                    compareMode === "side" ? "bg-[var(--color-ink)] text-white" : "text-[var(--color-ink-muted)]"
                  }`}
                >
                  Side-by-Side
                </button>
              </div>
              <div className="flex gap-1 rounded-lg border border-[var(--color-border-subtle)] bg-white p-1 text-xs">
                <button
                  type="button"
                  onClick={() => setViewportMode("desktop")}
                  className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1 font-semibold ${
                    viewportMode === "desktop" ? "bg-[var(--color-brand)] text-white" : "text-[var(--color-ink-muted)]"
                  }`}
                >
                  <Monitor className="h-3.5 w-3.5" aria-hidden="true" />
                  Desktop 1440px
                </button>
                <button
                  type="button"
                  onClick={() => setViewportMode("mobile")}
                  className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1 font-semibold ${
                    viewportMode === "mobile" ? "bg-[var(--color-brand)] text-white" : "text-[var(--color-ink-muted)]"
                  }`}
                >
                  <Smartphone className="h-3.5 w-3.5" aria-hidden="true" />
                  Mobile 320px
                </button>
              </div>
            </div>
          </div>

          {compareMode === "slider" && beforeImg && afterImg ? (
            <BeforeAfterSlider
              beforeSrc={absApiUrl(beforeImg)}
              afterSrc={absApiUrl(afterImg)}
              beforeLabel={`Before (${scan.before_violation_count})`}
              afterLabel={`After Verified (${scan.after_violation_count ?? "—"})`}
              altPrefix={`${viewportMode} preview`}
            />
          ) : (
            <div className="grid gap-5 md:grid-cols-2">
              <figure className="overflow-hidden rounded-2xl border border-[var(--color-border-subtle)] bg-white shadow-xs">
                <figcaption className="border-b border-[var(--color-border-subtle)] bg-[var(--color-surface-subtle)] px-4 py-2.5 text-xs font-semibold">
                  Before Patch ({scan.before_violation_count} violations)
                </figcaption>
                {beforeImg && (
                  <img
                    src={absApiUrl(beforeImg)}
                    alt={`${viewportMode} screenshot before accessibility patches`}
                    className="w-full"
                  />
                )}
              </figure>
              <figure className="overflow-hidden rounded-2xl border border-emerald-200 bg-white shadow-xs">
                <figcaption className="border-b border-emerald-200 bg-[var(--color-ok-soft)] px-4 py-2.5 text-xs font-semibold text-[var(--color-ok)]">
                  After Shadow-Verified Patch ({scan.after_violation_count ?? "—"} violations)
                </figcaption>
                {afterImg && (
                  <img
                    src={absApiUrl(afterImg)}
                    alt={`${viewportMode} screenshot after shadow-verified accessibility patches`}
                    className="w-full"
                  />
                )}
              </figure>
            </div>
          )}
        </section>
      )}

      {/* Live Keyboard Tab-Stop Order Visualizer (Accessibility Insights / Polypane inspired) */}
      {scan.keyboard_trace?.tab_sequence && scan.keyboard_trace.tab_sequence.length > 0 && (
        <section aria-labelledby="tabstop-heading" className="surface-card rounded-[24px] p-5 space-y-3">
          <h2 id="tabstop-heading" className="text-base font-bold text-[var(--color-ink)]">
            Live Keyboard Tab-Stop Order ({scan.keyboard_trace.steps_sampled ?? scan.keyboard_trace.tab_sequence.length} stops)
          </h2>
          <ol className="flex flex-wrap gap-2 text-xs">
            {scan.keyboard_trace.tab_sequence.map((stop, idx) => (
              <li
                key={`${stop.selector}-${idx}`}
                className="glass-pill inline-flex items-center gap-2 rounded-full px-3 py-1.5"
              >
                <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-[var(--color-brand)] font-mono text-[10px] font-bold text-white">
                  {idx + 1}
                </span>
                <span className="font-mono font-semibold text-[var(--color-ink)]">{stop.selector}</span>
                {stop.occluded && (
                  <span className="rounded bg-[var(--color-danger-soft)] px-1.5 py-0.5 text-[10px] font-semibold text-[var(--color-danger)]">
                    Occluded
                  </span>
                )}
                {!stop.outlineVisible && (
                  <span className="rounded bg-[var(--color-warn-soft)] px-1.5 py-0.5 text-[10px] font-semibold text-[var(--color-warn)]">
                    No Outline
                  </span>
                )}
              </li>
            ))}
          </ol>
        </section>
      )}

      {/* Violations & Exportable Patches */}
      <section aria-labelledby="findings-heading" className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 id="findings-heading" className="text-lg font-bold tracking-tight text-[var(--color-ink)]">
            Detected Violations &amp; Verified Patches ({filteredViolations.length} / {scan.violations.length})
          </h2>
          <div className="flex w-full flex-wrap items-center gap-2 sm:w-auto">
            <div className="flex max-w-full flex-wrap gap-1 rounded-lg border border-[var(--color-border-subtle)] bg-white p-1 text-xs">
              {(["ALL", "VERIFIED", "MANUAL", "CONTRAST", "OVERLAY"] as const).map((f) => (
                <button
                  key={f}
                  type="button"
                  onClick={() => setFilterMode(f)}
                  className={`whitespace-nowrap rounded-md px-2.5 py-1 font-semibold ${
                    filterMode === f ? "bg-[var(--color-ink)] text-white" : "text-[var(--color-ink-muted)] hover:text-[var(--color-ink)]"
                  }`}
                >
                  {f === "ALL" ? "All" : f === "VERIFIED" ? "Verified" : f === "MANUAL" ? "Human Review" : f === "CONTRAST" ? "Contrast" : "Overlay"}
                </button>
              ))}
            </div>
            <div className="flex max-w-full flex-wrap gap-1 rounded-lg border border-[var(--color-border-subtle)] bg-white p-1 text-xs">
              {(["diff", "css", "liquid", "wp", "prompt"] as const).map((tab) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => setExportTab(tab)}
                  className={`whitespace-nowrap rounded-md px-2.5 py-1 font-semibold ${
                    exportTab === tab
                      ? "bg-[var(--color-brand)] text-white"
                      : "text-[var(--color-ink-muted)] hover:text-[var(--color-ink)]"
                  }`}
                >
                  {tab === "diff"
                    ? "Diff"
                    : tab === "css"
                    ? "CSS"
                    : tab === "liquid"
                    ? "Shopify"
                    : tab === "wp"
                    ? "WordPress"
                    : "AI fix_prompt"}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="space-y-4">
          {filteredViolations.map((v) => {
            const patch = v.patches[0];
            const snippet =
              exportTab === "css"
                ? patch?.css_snippet || patch?.unified_diff
                : exportTab === "liquid"
                ? patch?.liquid_snippet || patch?.unified_diff
                : exportTab === "wp"
                ? patch?.wordpress_snippet || patch?.unified_diff
                : exportTab === "prompt"
                ? `Fix WCAG ${v.wcag_sc} (${v.rule_id}) on selector "${v.css_selector}".\nImpact: ${v.impact_summary}\nProposed minimal patch:\n${patch?.unified_diff || patch?.css_snippet || "Verify in browser and add semantic HTML fix."}\nVerify with Playwright Chromium that violation count decreases with zero regressions.`
                : patch?.unified_diff;

            return (
              <article
                key={v.id}
                className="rounded-2xl border border-[var(--color-border-subtle)] bg-white p-5 shadow-xs space-y-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <span className="rounded bg-[var(--color-surface-subtle)] px-2 py-0.5 font-mono font-semibold">
                      {v.source_layer}
                    </span>
                    <span className="rounded bg-[var(--color-brand-soft)] px-2 py-0.5 font-semibold text-[var(--color-brand)]">
                      WCAG {v.wcag_sc}
                    </span>
                    <span className="font-semibold text-[var(--color-ink)]">{v.rule_id}</span>
                  </div>
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                      v.status === "PATCHED_VERIFIED"
                        ? "bg-[var(--color-ok-soft)] text-[var(--color-ok)]"
                        : "bg-[var(--color-warn-soft)] text-[var(--color-warn)]"
                    }`}
                  >
                    {v.status === "PATCHED_VERIFIED" ? (
                      <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                    ) : (
                      <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
                    )}
                    {v.status}
                  </span>
                </div>
                <p className="text-sm text-[var(--color-ink)]">{v.impact_summary}</p>
                <p className="font-mono text-xs text-[var(--color-ink-muted)]">Selector: {v.css_selector}</p>

                {(() => {
                  const sr = screenReaderPreview(v.rule_id, v.css_selector);
                  if (!sr) return null;
                  return (
                    <div className="grid gap-2 rounded-lg border border-[var(--color-border-subtle)] bg-[var(--color-surface-subtle)] p-3 text-xs sm:grid-cols-2">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <span className="font-semibold text-[var(--color-danger)]">Screen reader before: </span>
                          <span className="text-[var(--color-ink-muted)]">{sr.before}</span>
                        </div>
                        <button
                          type="button"
                          onClick={() => toggleSpeak(`${v.id}-before`, `Before fix, screen reader announces: ${sr.before}`)}
                          aria-label={`Listen to before screen-reader announcement for ${v.rule_id}`}
                          className="shrink-0 rounded-full border border-[var(--color-border-strong)] bg-white p-1 text-[var(--color-ink)] hover:text-[var(--color-brand)]"
                        >
                          {speakingId === `${v.id}-before` ? <Square className="h-3 w-3" aria-hidden="true" /> : <Volume2 className="h-3 w-3" aria-hidden="true" />}
                        </button>
                      </div>
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <span className="font-semibold text-[var(--color-ok)]">After fix: </span>
                          <span className="text-[var(--color-ink)]">{sr.after}</span>
                        </div>
                        <button
                          type="button"
                          onClick={() => toggleSpeak(`${v.id}-after`, `After fix, screen reader announces: ${sr.after}`)}
                          aria-label={`Listen to after screen-reader announcement for ${v.rule_id}`}
                          className="shrink-0 rounded-full border border-[var(--color-border-strong)] bg-white p-1 text-[var(--color-ok)]"
                        >
                          {speakingId === `${v.id}-after` ? <Square className="h-3 w-3" aria-hidden="true" /> : <Volume2 className="h-3 w-3" aria-hidden="true" />}
                        </button>
                      </div>
                    </div>
                  );
                })()}

                {patch?.oklch_metadata && (
                  <div className="flex flex-wrap items-center gap-3 rounded-lg bg-[var(--color-surface-subtle)] p-3 text-xs">
                    <span
                      className="inline-block h-5 w-5 rounded border border-slate-300"
                      style={{ backgroundColor: patch.oklch_metadata.original_fg_hex }}
                      aria-hidden="true"
                    />
                    <span className="font-mono">
                      {patch.oklch_metadata.original_fg_hex} ({patch.oklch_metadata.original_wcag_ratio}:1)
                    </span>
                    <span aria-hidden="true">&rarr;</span>
                    <span
                      className="inline-block h-5 w-5 rounded border border-slate-300"
                      style={{ backgroundColor: patch.oklch_metadata.fixed_fg_hex }}
                      aria-hidden="true"
                    />
                    <span className="font-mono font-semibold text-[var(--color-ok)]">
                      {patch.oklch_metadata.fixed_fg_hex} ({patch.oklch_metadata.fixed_wcag_ratio}:1 · Lc{" "}
                      {patch.oklch_metadata.fixed_apca_lc} · drift {patch.oklch_metadata.hue_drift_deg.toFixed(2)}°)
                    </span>
                  </div>
                )}

                {snippet && (
                  <div className="relative">
                    <button
                      type="button"
                      onClick={() => copySnippet(v.id, snippet)}
                      className="absolute right-2.5 top-2.5 inline-flex items-center gap-1 rounded bg-slate-700 px-2 py-1 text-[11px] font-semibold text-white hover:bg-slate-600"
                    >
                      {copiedId === v.id ? <Check className="h-3 w-3" aria-hidden="true" /> : <Copy className="h-3 w-3" aria-hidden="true" />}
                      {copiedId === v.id ? "Copied" : "Copy"}
                    </button>
                    <pre className="overflow-x-auto rounded-xl bg-slate-900 p-3.5 pr-20 text-xs text-slate-100">
                      {snippet}
                    </pre>
                  </div>
                )}
              </article>
            );
          })}
        </div>
      </section>

      {/* Live Pipeline Trace */}
      <section aria-labelledby="stream-heading" className="rounded-2xl border border-[var(--color-border-subtle)] bg-white p-5 shadow-xs">
        <h2 id="stream-heading" className="text-base font-bold text-[var(--color-ink)]">
          Pipeline Execution Trace {running ? "(Running...)" : ""}
        </h2>
        <ol className="mt-3 space-y-2 text-xs">
          {scan.events.map((ev) => (
            <li
              key={ev.seq}
              className="flex items-start gap-3 rounded-lg bg-[var(--color-surface-subtle)] px-3 py-2"
            >
              <span className="shrink-0 rounded border border-[var(--color-border-subtle)] bg-white px-1.5 py-0.5 font-mono font-semibold text-[var(--color-brand)]">
                {ev.stage}
              </span>
              <span className="text-[var(--color-ink)]">{ev.message}</span>
            </li>
          ))}
        </ol>
      </section>

      {/* Evidence Hash & Interactive Guided Manual Checklist */}
      {scan.evidence && (
        <section className="rounded-2xl border border-[var(--color-border-subtle)] bg-white p-6 shadow-xs space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="flex items-start gap-3">
              <ShieldCheck className="h-5 w-5 shrink-0 text-[var(--color-ok)]" aria-hidden="true" />
              <div className="space-y-1">
                <h2 className="text-base font-bold text-[var(--color-ink)]">
                  Tamper-Evident Evidence Bundle &amp; Guided Manual Checklist
                </h2>
                <p className="font-mono text-xs break-all text-[var(--color-ink-muted)]">
                  SHA-256: {scan.evidence.bundle_sha256}
                </p>
              </div>
            </div>
            <span className="rounded-full bg-[var(--color-brand-soft)] px-3 py-1 text-xs font-semibold text-[var(--color-brand)]">
              {manualDoneCount} / {scan.guided_manual_checklist.length} manual checks done
            </span>
          </div>
          <div className="rounded-xl border border-[var(--color-border-subtle)] bg-[var(--color-surface-subtle)] p-4 space-y-2 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="font-bold text-[var(--color-ink)]">Draft Accessibility Progress Statement (FTC-Safe)</p>
              <button
                type="button"
                onClick={() =>
                  copySnippet(
                    "stmt",
                    `Accessibility Progress Statement for ${scan.target_url} (updated ${new Date().toISOString().slice(0, 10)}): We are actively remediating accessibility barriers directly in our source code without third-party overlay widgets. Automated Playwright Chromium verification reduced detected issues from ${scan.before_violation_count} to ${scan.after_violation_count ?? scan.before_violation_count}. Because automated checking covers ~30%-57% of WCAG issues (static floor) plus dynamic probes, we pair these checks with ongoing manual screen-reader review. If you encounter any barrier, please contact our team.`
                  )
                }
                className="inline-flex items-center gap-1 rounded-md border border-[var(--color-border-strong)] bg-white px-2.5 py-1 font-semibold text-[var(--color-ink)]"
              >
                {copiedId === "stmt" ? <Check className="h-3 w-3 text-[var(--color-ok)]" aria-hidden="true" /> : <Copy className="h-3 w-3" aria-hidden="true" />}
                {copiedId === "stmt" ? "Copied" : "Copy Statement"}
              </button>
            </div>
            <p className="leading-relaxed text-[var(--color-ink-muted)]">
              Accessibility Progress Statement for <strong>{scan.target_url}</strong>: We are actively remediating accessibility barriers directly in our source code without third-party overlay widgets. Automated Playwright Chromium verification reduced detected issues from <strong>{scan.before_violation_count}</strong> to <strong>{scan.after_violation_count ?? scan.before_violation_count}</strong>. Because automated checking covers ~30%–57% of WCAG issues (static floor) plus dynamic probes, we pair these checks with ongoing manual screen-reader review.
            </p>
          </div>

          <ul className="space-y-2 text-sm">
            {scan.guided_manual_checklist.map((item) => (
              <li key={item.id} className="rounded-xl bg-[var(--color-surface-subtle)] p-3.5">
                <label className="flex cursor-pointer items-start gap-3">
                  <input
                    type="checkbox"
                    checked={Boolean(checkedManual[item.id])}
                    onChange={(e) =>
                      setCheckedManual((prev) => ({ ...prev, [item.id]: e.target.checked }))
                    }
                    className="mt-1 h-4 w-4 accent-[var(--color-brand)]"
                  />
                  <div>
                    <p className="font-semibold text-[var(--color-ink)]">
                      {item.id}: {item.title}{" "}
                      <span className="text-xs font-normal text-[var(--color-ink-muted)]">
                        ({item.tool} · ~{item.est_min} min)
                      </span>
                    </p>
                    <p className="mt-0.5 text-xs text-[var(--color-ink-muted)]">{item.instructions}</p>
                  </div>
                </label>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
