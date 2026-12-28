"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Moon, Sun } from "lucide-react";
import { ProofA11yLogo } from "./ProofA11yLogo";

export function Navbar() {
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [lang, setLang] = useState<"en" | "bn">("en");

  useEffect(() => {
    const saved = window.localStorage.getItem("proofa11y-theme") as "light" | "dark" | null;
    if (saved === "dark" || saved === "light") {
      setTheme(saved);
      document.documentElement.setAttribute("data-theme", saved);
    }
    const savedLang = window.localStorage.getItem("proofa11y-lang") as "en" | "bn" | null;
    if (savedLang === "bn" || savedLang === "en") {
      setLang(savedLang);
      document.documentElement.setAttribute("lang", savedLang);
    }
  }, []);

  function toggleLang() {
    const next = lang === "en" ? "bn" : "en";
    setLang(next);
    document.documentElement.setAttribute("lang", next);
    window.localStorage.setItem("proofa11y-lang", next);
    window.dispatchEvent(new CustomEvent("proofa11y-lang", { detail: next }));
  }

  function toggleTheme() {
    const next = theme === "light" ? "dark" : "light";
    setTheme(next);
    document.documentElement.setAttribute("data-theme", next);
    window.localStorage.setItem("proofa11y-theme", next);
  }

  return (
    <div className="sticky top-0 z-50 px-2.5 pt-2.5 sm:px-5 sm:pt-3">
      <header className="lg-bar mx-auto flex h-[58px] max-w-6xl items-center justify-between gap-2 rounded-[24px] px-3 sm:h-[62px] sm:gap-3 sm:rounded-[26px] sm:px-5">
        <Link href="/" className="min-w-0 shrink-0 focus-visible:rounded-xl">
          <ProofA11yLogo size={30} />
        </Link>

        <nav
          aria-label="Primary navigation"
          className="hidden items-center gap-1 rounded-full border border-[var(--color-border-subtle)] bg-[var(--color-surface-subtle)]/65 px-1.5 py-1 md:flex"
        >
          <Link
            href="/#demo-targets"
            className="rounded-full px-3.5 py-1 text-xs font-semibold text-[var(--color-ink-muted)] transition hover:bg-white/60 hover:text-[var(--color-ink)]"
          >
            Live Demos
          </Link>
          <Link
            href="/#oklch-solver"
            className="rounded-full px-3.5 py-1 text-xs font-semibold text-[var(--color-ink-muted)] transition hover:bg-white/60 hover:text-[var(--color-ink)]"
          >
            OKLCH Solver
          </Link>
          <Link
            href="/#pricing"
            className="rounded-full px-3.5 py-1 text-xs font-semibold text-[var(--color-ink-muted)] transition hover:bg-white/60 hover:text-[var(--color-ink)]"
          >
            Pricing
          </Link>
        </nav>

        <div className="flex items-center gap-1.5 sm:gap-2">
          <button
            type="button"
            onClick={toggleLang}
            aria-label={lang === "en" ? "Switch interface language to Bengali" : "Switch interface language to English"}
            className="glass-pill inline-flex h-8 items-center justify-center rounded-full px-2.5 text-[11px] font-bold text-[var(--color-ink)] transition hover:scale-105 sm:h-9"
          >
            {lang === "en" ? "বাংলা" : "EN"}
          </button>
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={theme === "light" ? "Switch to dark espresso theme" : "Switch to light sage theme"}
            className="glass-pill inline-flex h-9 w-9 items-center justify-center rounded-full text-[var(--color-ink)] transition hover:scale-105"
          >
            {theme === "light" ? (
              <Moon className="h-4 w-4" aria-hidden="true" />
            ) : (
              <Sun className="h-4 w-4" aria-hidden="true" />
            )}
          </button>
          <Link
            href="/dashboard"
            className="btn-gloss inline-flex shrink-0 items-center gap-1 whitespace-nowrap px-3 py-1.5 text-[11px] font-semibold sm:gap-1.5 sm:px-4 sm:py-2 sm:text-xs"
          >
            Workspace
            <ArrowRight className="h-3 w-3 sm:h-3.5 sm:w-3.5" aria-hidden="true" />
          </Link>
        </div>
      </header>
    </div>
  );
}
