"use client";

import { useState } from "react";
import { Check, Copy, Palette } from "lucide-react";
import { solveOklch, type OklchResult } from "@/lib/api";

const PRESETS = [
  { label: "Coral CTA", fg: "#ff7a45", bg: "#ffffff" },
  { label: "Dark Slate", fg: "#94a3b8", bg: "#0f172a" },
  { label: "Emerald Link", fg: "#4ade80", bg: "#ffffff" },
  { label: "Sky Blue", fg: "#38bdf8", bg: "#f8fafc" },
];

const VISION_MODES = [
  { id: "normal", label: "Normal Vision", filter: "none" },
  { id: "grayscale", label: "Grayscale", filter: "grayscale(100%)" },
  { id: "deutan", label: "Deuteranopia", filter: "url(#pa-deutan)" },
  { id: "protan", label: "Protanopia", filter: "url(#pa-protan)" },
] as const;

export function OklchWorkbench() {
  const [fg, setFg] = useState("#ff7a45");
  const [bg, setBg] = useState("#ffffff");
  const [fontPx, setFontPx] = useState(16);
  const [result, setResult] = useState<OklchResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [visionMode, setVisionMode] = useState<(typeof VISION_MODES)[number]["id"]>("normal");

  async function runSolve(nextFg = fg, nextBg = bg, nextSize = fontPx) {
    setLoading(true);
    setError(null);
    setCopied(false);
    try {
      const data = await solveOklch(nextFg, nextBg, nextSize, 400);
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not solve color pair");
    } finally {
      setLoading(false);
    }
  }

  function applyPreset(p: (typeof PRESETS)[number]) {
    setFg(p.fg);
    setBg(p.bg);
    runSolve(p.fg, p.bg, fontPx);
  }

  async function copyCss() {
    if (!result) return;
    await navigator.clipboard.writeText(`color: ${result.fixed_fg_hex}; /* WCAG ${result.fixed_wcag_ratio}:1 | APCA Lc ${result.fixed_apca_lc} */`);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }

  return (
    <section
      id="oklch-solver"
      aria-labelledby="oklch-heading"
      className="surface-card rounded-[24px] p-6 sm:p-8"
    >
      <div className="mb-5 flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-[var(--color-brand)]">
            <Palette className="h-3.5 w-3.5" aria-hidden="true" />
            Deterministic Math Core · 0 LLM Tokens
          </p>
          <h2 id="oklch-heading" className="font-display mt-1 text-2xl text-[var(--color-ink)]">
            OKLCH <span className="font-italic-accent grad-text">Brand-Preserving</span> Dual Contrast Solver
          </h2>
          <p className="mt-1 max-w-2xl text-sm text-[var(--color-ink-muted)]">
            Locks brand hue strictly invariant in OKLCH space to satisfy both WCAG 2.1 AA and{" "}
            <span>Perceptual Contrast Lc (APCA candidate method in public beta)</span>.
          </p>
        </div>
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Preset brand color pairs">
          {PRESETS.map((p) => (
            <button
              key={p.label}
              type="button"
              onClick={() => applyPreset(p)}
              className="inline-flex items-center gap-1.5 rounded-full border border-[var(--color-border-subtle)] bg-[var(--color-surface-subtle)] px-2.5 py-1 text-xs font-medium text-[var(--color-ink)] hover:border-[var(--color-brand)]"
            >
              <span
                className="h-2.5 w-2.5 rounded-full border border-slate-300"
                style={{ backgroundColor: p.fg }}
                aria-hidden="true"
              />
              {p.label}
            </button>
          ))}
        </div>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          runSolve();
        }}
        className="grid gap-4 sm:grid-cols-4 items-end"
      >
        <div>
          <label htmlFor="fg-hex" className="block text-xs font-semibold text-[var(--color-ink)]">
            Foreground Hex
          </label>
          <div className="mt-1 flex items-center gap-2">
            <input
              type="color"
              aria-label="Pick foreground color"
              value={/^#[0-9a-fA-F]{6}$/.test(fg) ? fg : "#ff7a45"}
              onChange={(e) => setFg(e.target.value)}
              className="h-9 w-9 shrink-0 cursor-pointer rounded border border-[var(--color-border-subtle)] bg-white p-0.5"
            />
            <input
              id="fg-hex"
              type="text"
              value={fg}
              onChange={(e) => setFg(e.target.value)}
              className="w-full rounded-lg border border-[var(--color-border-strong)] px-3 py-2 text-sm font-mono"
            />
          </div>
        </div>
        <div>
          <label htmlFor="bg-hex" className="block text-xs font-semibold text-[var(--color-ink)]">
            Background Hex
          </label>
          <div className="mt-1 flex items-center gap-2">
            <input
              type="color"
              aria-label="Pick background color"
              value={/^#[0-9a-fA-F]{6}$/.test(bg) ? bg : "#ffffff"}
              onChange={(e) => setBg(e.target.value)}
              className="h-9 w-9 shrink-0 cursor-pointer rounded border border-[var(--color-border-subtle)] bg-white p-0.5"
            />
            <input
              id="bg-hex"
              type="text"
              value={bg}
              onChange={(e) => setBg(e.target.value)}
              className="w-full rounded-lg border border-[var(--color-border-strong)] px-3 py-2 text-sm font-mono"
            />
          </div>
        </div>
        <div>
          <label htmlFor="font-px" className="block text-xs font-semibold text-[var(--color-ink)]">
            Font Size (px)
          </label>
          <input
            id="font-px"
            type="number"
            min={10}
            max={96}
            value={fontPx}
            onChange={(e) => setFontPx(Number(e.target.value))}
            className="mt-1 w-full rounded-lg border border-[var(--color-border-strong)] px-3 py-2 text-sm"
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="btn-gloss px-5 py-2.5 text-sm font-semibold"
        >
          {loading ? "Solving..." : "Solve Contrast"}
        </button>
      </form>

      {error && (
        <p role="alert" className="mt-3 text-sm text-[var(--color-danger)]">
          {error}
        </p>
      )}

      {result && (
        <div className="mt-6 space-y-3">
          {/* Stark-inspired SVG color-vision simulation matrices */}
          <svg width="0" height="0" className="absolute" aria-hidden="true">
            <defs>
              <filter id="pa-deutan">
                <feColorMatrix
                  type="matrix"
                  values="0.625 0.375 0 0 0  0.7 0.3 0 0 0  0 0.3 0.7 0 0  0 0 0 1 0"
                />
              </filter>
              <filter id="pa-protan">
                <feColorMatrix
                  type="matrix"
                  values="0.567 0.433 0 0 0  0.558 0.442 0 0 0  0 0.242 0.758 0 0  0 0 0 1 0"
                />
              </filter>
            </defs>
          </svg>
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-semibold text-[var(--color-ink-muted)]">Vision Simulation (Stark-inspired):</span>
            <div className="flex flex-wrap gap-1 rounded-full border border-[var(--color-border-subtle)] bg-[var(--color-surface-subtle)] p-0.5">
              {VISION_MODES.map((m) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => setVisionMode(m.id)}
                  className={`rounded-full px-2.5 py-1 text-[11px] font-semibold transition ${
                    visionMode === m.id
                      ? "bg-[var(--color-brand)] text-white"
                      : "text-[var(--color-ink-muted)] hover:text-[var(--color-ink)]"
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>
          </div>
          <div
            className="grid gap-4 sm:grid-cols-2"
            style={{ filter: VISION_MODES.find((m) => m.id === visionMode)?.filter || "none" }}
          >
            <div
              className="rounded-xl border border-[var(--color-border-subtle)] p-5"
              style={{ backgroundColor: result.bg_hex, color: result.original_fg_hex }}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold uppercase tracking-wide">
                  Before ({result.original_fg_hex})
                </span>
                <span className="rounded bg-black/75 px-2 py-0.5 text-[11px] font-semibold text-white">
                  {result.already_compliant ? "Pass" : "Needs Fix"}
                </span>
              </div>
              <p className="mt-2 text-lg font-semibold">Sample button &amp; body copy</p>
              <p className="mt-2 text-xs font-mono">
                WCAG {result.original_wcag_ratio}:1 · Lc {result.original_apca_lc}
              </p>
            </div>
            <div
              className="rounded-xl border-2 border-[var(--color-brand)] p-5"
              style={{ backgroundColor: result.bg_hex, color: result.fixed_fg_hex }}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold uppercase tracking-wide">
                  After ({result.fixed_fg_hex})
                </span>
                <span className="rounded bg-emerald-800 px-2 py-0.5 text-[11px] font-semibold text-white">
                  WCAG AA + APCA Pass
                </span>
              </div>
              <p className="mt-2 text-lg font-semibold">Sample button &amp; body copy</p>
              <p className="mt-2 text-xs font-mono">
                WCAG {result.fixed_wcag_ratio}:1 · Lc {result.fixed_apca_lc} · Hue Drift{" "}
                {result.hue_drift_deg.toFixed(2)}° · {result.elapsed_ms.toFixed(2)}ms
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-[var(--color-surface-subtle)] px-4 py-2.5 text-xs">
            <span className="font-mono text-[var(--color-ink)]">
              color: <strong>{result.fixed_fg_hex}</strong>; /* OKLab ΔE {result.oklab_delta_e.toFixed(4)} · {result.direction} */
            </span>
            <button
              type="button"
              onClick={copyCss}
              className="inline-flex items-center gap-1.5 rounded-md border border-[var(--color-border-strong)] bg-white px-2.5 py-1 font-semibold text-[var(--color-ink)] hover:bg-[var(--color-surface-subtle)]"
            >
              {copied ? <Check className="h-3.5 w-3.5 text-[var(--color-ok)]" aria-hidden="true" /> : <Copy className="h-3.5 w-3.5" aria-hidden="true" />}
              {copied ? "Copied" : "Copy CSS"}
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
