import type { Metadata } from "next";
import { DM_Serif_Display, Instrument_Serif, Inter, JetBrains_Mono } from "next/font/google";
import { Navbar } from "@/components/Navbar";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const dmSerif = DM_Serif_Display({ subsets: ["latin"], weight: "400", variable: "--font-dm-serif" });
const instrumentSerif = Instrument_Serif({
  subsets: ["latin"],
  weight: "400",
  style: ["italic"],
  variable: "--font-instrument-serif",
});
const jetbrainsMono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-jetbrains-mono" });

export const metadata: Metadata = {
  title: "ProofA11y — Browser-Verified, Zero-Overlay Web Accessibility Remediation",
  description:
    "Fix real WCAG 2.2 accessibility barriers directly in your source code with 0.00° hue-drift OKLCH contrast math, Playwright shadow verification, and SHA-256 signed proof bundles.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="en"
      className={`${inter.variable} ${dmSerif.variable} ${instrumentSerif.variable} ${jetbrainsMono.variable}`}
      suppressHydrationWarning
    >
      <body className="min-h-screen flex flex-col">
        <a href="#main-content" className="skip-link">
          Skip to main content
        </a>
        <Navbar />

        <main id="main-content" className="flex-1">
          {children}
        </main>

        <footer
          style={{ backgroundColor: "var(--footer-bg)", color: "var(--footer-ink)" }}
          className="mt-16 py-10"
        >
          <div className="mx-auto max-w-6xl space-y-3 px-4 text-xs sm:px-6">
            <p className="font-semibold text-white">
              Honest Automated Coverage Disclosure
            </p>
            <p className="max-w-4xl leading-relaxed" style={{ color: "var(--footer-muted)" }}>
              Automated accessibility testing detects roughly 30%–57% of WCAG issues by volume
              (static rule floor), supplemented by ProofA11y&apos;s dynamic keyboard, focus-occlusion,
              320px reflow, and overlay-script runtime probes. Automated verification never reaches
              100%; every ProofA11y evidence bundle pairs automated proof with a guided manual
              screen-reader checklist. ProofA11y never claims &ldquo;100% WCAG or ADA compliant&rdquo;.
            </p>
            <p style={{ color: "var(--footer-muted)" }}>
              APCA terminology notice: Lc values are reported strictly as{" "}
              <em>Perceptual Contrast Lc (APCA candidate method in public beta)</em> alongside legal
              WCAG 2.1/2.2 contrast ratios. Credits: Playwright, axe-core (MPL-2.0), Myndex APCA
              0.0.98G-4g, FastAPI, Next.js, Tailwind CSS v4.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
