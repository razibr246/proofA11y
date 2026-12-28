"use client";

import { useState } from "react";
import { calculateIrsSec44NetMonthly } from "@/lib/api";

const TIERS = [
  { name: "Starter", price: 29, scope: "25 pages, weekly monitoring, copy-paste + GitHub PRs, signed PDF" },
  { name: "Growth", price: 99, scope: "150 pages, checkout probes, overlay removal kit, CI gate" },
  { name: "Agency", price: 299, scope: "750 pages across 15 client sites, white-label PDFs, RBAC" },
];

export function RoiCalculator() {
  const [tierIndex, setTierIndex] = useState(0);
  const [irsEligible, setIrsEligible] = useState(true);
  const tier = TIERS[tierIndex];
  const netMonthly = calculateIrsSec44NetMonthly(tier.price, irsEligible);

  return (
    <section
      id="pricing"
      aria-labelledby="pricing-heading"
      className="surface-card rounded-[24px] p-6 sm:p-8"
    >
      <div className="mb-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="font-mono text-xs font-semibold uppercase tracking-wide text-[var(--color-brand)]">
            Transparent Pricing · $0.011/page COGS
          </p>
          <h2 id="pricing-heading" className="font-display mt-1 text-2xl text-[var(--color-ink)]">
            Plans &amp; <span className="font-italic-accent grad-text">IRS Section 44</span> Calculator
          </h2>
        </div>
        <label className="flex items-center gap-2 text-sm text-[var(--color-ink)]">
          <input
            type="checkbox"
            checked={irsEligible}
            onChange={(e) => setIrsEligible(e.target.checked)}
            className="h-4 w-4 accent-[var(--color-brand)]"
          />
          Eligible U.S. small business (50% Disabled Access Credit)
        </label>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {TIERS.map((t, idx) => {
          const active = idx === tierIndex;
          const displayNet = calculateIrsSec44NetMonthly(t.price, irsEligible);
          return (
            <button
              key={t.name}
              type="button"
              onClick={() => setTierIndex(idx)}
              className={`rounded-[20px] border p-5 text-left transition ${
                active
                  ? "border-[var(--color-brand)] bg-[var(--color-brand-soft)] shadow-xs"
                  : "glass hover:border-[var(--color-border-strong)]"
              }`}
            >
              <p className="text-sm font-semibold text-[var(--color-ink)]">{t.name}</p>
              <p className="mt-2 text-3xl font-bold text-[var(--color-ink)]">
                ${t.price}
                <span className="text-sm font-normal text-[var(--color-ink-muted)]">/mo</span>
              </p>
              {irsEligible && (
                <p className="mt-1 text-xs font-semibold text-[var(--color-ok)]">
                  Illustrative net: ${displayNet.toFixed(2)}/mo after credit*
                </p>
              )}
              <p className="mt-3 text-xs text-[var(--color-ink-muted)]">{t.scope}</p>
            </button>
          );
        })}
      </div>

      <p className="mt-4 text-xs text-[var(--color-ink-muted)]">
        Selected: <strong>{tier.name}</strong> (${tier.price}/mo list,{" "}
        <strong>${netMonthly.toFixed(2)}/mo</strong> illustrative net). *Per IRS Code Section 44
        summary guidance, eligible U.S. small businesses (&le;30 employees or &le;$1M gross receipts)
        may claim a 50% Disabled Access Credit up to $5,000/year. Confirm tax eligibility with a
        qualified advisor. Global billing via Paddle MoR; Bangladesh BDT via PortPos.
      </p>
    </section>
  );
}
