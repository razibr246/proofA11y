"use client";

import { useState } from "react";

export function BeforeAfterSlider({
  beforeSrc,
  afterSrc,
  beforeLabel,
  afterLabel,
  altPrefix,
}: {
  beforeSrc: string;
  afterSrc: string;
  beforeLabel: string;
  afterLabel: string;
  altPrefix: string;
}) {
  const [pos, setPos] = useState(50);

  return (
    <div className="surface-card overflow-hidden rounded-[24px] p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-semibold">
        <span className="rounded-full bg-[var(--color-surface-subtle)] px-2.5 py-1 text-[var(--color-ink)]">
          {beforeLabel}
        </span>
        <span className="font-mono text-[11px] text-[var(--color-ink-muted)]">
          Drag or use arrow keys · {pos}% split
        </span>
        <span className="rounded-full bg-[var(--color-ok-soft)] px-2.5 py-1 text-[var(--color-ok)]">
          {afterLabel}
        </span>
      </div>

      <div className="relative overflow-hidden rounded-xl border border-[var(--color-border-subtle)] bg-white select-none">
        {/* After image (base layer) */}
        <img
          src={afterSrc}
          alt={`${altPrefix} after shadow-verified patches`}
          className="block w-full"
        />
        {/* Before image (clipped overlay) */}
        <div
          className="pointer-events-none absolute inset-0 overflow-hidden"
          style={{ clipPath: `inset(0 ${100 - pos}% 0 0)` }}
        >
          <img
            src={beforeSrc}
            alt={`${altPrefix} before patches`}
            className="block w-full"
          />
        </div>
        {/* Vertical divider line */}
        <div
          className="pointer-events-none absolute inset-y-0 w-0.5 bg-[var(--color-brand)] shadow-md"
          style={{ left: `${pos}%` }}
          aria-hidden="true"
        >
          <div className="absolute left-1/2 top-1/2 flex h-9 w-9 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border-2 border-white bg-[var(--color-brand)] text-xs font-bold text-white shadow-lg">
            ↔
          </div>
        </div>
        {/* Accessible native range overlay for pointer + keyboard control */}
        <label htmlFor="ba-slider-range" className="sr-only">
          Compare before and after screenshots
        </label>
        <input
          id="ba-slider-range"
          type="range"
          min={0}
          max={100}
          value={pos}
          onChange={(e) => setPos(Number(e.target.value))}
          className="absolute inset-0 h-full w-full cursor-ew-resize opacity-0"
        />
      </div>
    </div>
  );
}
