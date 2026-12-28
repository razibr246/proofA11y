"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertTriangle,
  ArrowRight,
  Building2,
  CheckCircle2,
  Eye,
  HeartHandshake,
  Play,
  ShieldCheck,
  Store,
  XCircle,
} from "lucide-react";
import { API_BASE, type ScanSummary } from "@/lib/api";

interface DashboardData {
  organization: { id: string; name: string; plan_tier: string; monthly_page_quota: number; role: string };
  metrics: {
    total_scans: number;
    completed_scans: number;
    total_violations_detected: number;
    verified_patches: number;
    pending_approvals: number;
    total_llm_cost_usd: number;
  };
}

interface ProfileInfo {
  id: string;
  email: string;
  full_name: string;
  is_superadmin: boolean;
}

interface ApprovalItem {
  id: string;
  scan_id: string;
  action_type: string;
  state: string;
  payload: { target_url?: string; before_count?: number; after_count?: number; patch_count?: number };
  external_ref: string | null;
  decided_at: string | null;
  created_at: string;
}

interface AdminTelemetry {
  organizations: number;
  total_scans: number;
  total_input_tokens: number;
  total_output_tokens: number;
  total_estimated_cost_usd: number;
  emergency_kill_switch: boolean;
  max_scan_llm_budget_usd: number;
}

const DEMO_ACCOUNTS = [
  {
    name: "Maya Rahman",
    org: "Crumb & Honey Bakery",
    role: "OWNER · STARTER",
    email: "maya@crumbandhoney.demo",
    password: "DemoPassword123!",
    icon: Store,
  },
  {
    name: "Rafiq Hossain",
    org: "Shanti Civic & Education Trust",
    role: "EDITOR · FREE",
    email: "rafiq@shanticivic.demo",
    password: "DemoPassword123!",
    icon: HeartHandshake,
  },
  {
    name: "Tariq Ahmed",
    org: "PixelCraft Web Agency",
    role: "ADMIN · AGENCY",
    email: "tariq@pixelcraft.demo",
    password: "DemoPassword123!",
    icon: Building2,
  },
  {
    name: "Elena Morales",
    org: "Oakridge Town Portal",
    role: "VIEWER · GROWTH",
    email: "elena@townportal.demo",
    password: "DemoPassword123!",
    icon: Eye,
  },
  {
    name: "Platform Superadmin",
    org: "ProofA11y Labs HQ",
    role: "SUPERADMIN · AGENCY",
    email: "admin@proofa11y.demo",
    password: "DemoPassword123!",
    icon: ShieldCheck,
  },
];

export default function DashboardPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("register");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [orgName, setOrgName] = useState("");
  const [token, setToken] = useState<string | null>(null);
  const [dash, setDash] = useState<DashboardData | null>(null);
  const [profile, setProfile] = useState<ProfileInfo | null>(null);
  const [orgScans, setOrgScans] = useState<ScanSummary[]>([]);
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);
  const [adminTelemetry, setAdminTelemetry] = useState<AdminTelemetry | null>(null);
  const [scanUrl, setScanUrl] = useState("");
  const [scanBusy, setScanBusy] = useState(false);
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [demoBusy, setDemoBusy] = useState<string | null>(null);

  function authHeaders(bearer?: string | null): Record<string, string> {
    const h: Record<string, string> = {};
    if (bearer) h.Authorization = `Bearer ${bearer}`;
    return h;
  }

  async function loadDashboard(bearer?: string | null) {
    const headers = authHeaders(bearer);
    const [dashRes, meRes, scansRes, appRes] = await Promise.all([
      fetch(`${API_BASE}/api/v1/org/dashboard`, { credentials: "include", headers }),
      fetch(`${API_BASE}/api/v1/auth/me`, { credentials: "include", headers }),
      fetch(`${API_BASE}/api/v1/scans`, { credentials: "include", headers }),
      fetch(`${API_BASE}/api/v1/approvals`, { credentials: "include", headers }),
    ]);
    if (dashRes.ok) {
      setDash(await dashRes.json());
    }
    if (meRes.ok) {
      const meData = await meRes.json();
      const user: ProfileInfo | null = meData.user || null;
      setProfile(user);
      if (user?.is_superadmin) {
        const admRes = await fetch(`${API_BASE}/api/v1/admin/telemetry`, { credentials: "include", headers });
        if (admRes.ok) setAdminTelemetry(await admRes.json());
      } else {
        setAdminTelemetry(null);
      }
    }
    if (scansRes.ok) {
      setOrgScans(await scansRes.json());
    }
    if (appRes.ok) {
      setApprovals(await appRes.json());
    }
  }

  useEffect(() => {
    const saved = typeof window !== "undefined" ? window.sessionStorage.getItem("proofa11y_token") : null;
    if (saved && !token) {
      setToken(saved);
      loadDashboard(saved).catch(() => {});
    } else {
      loadDashboard(token).catch(() => {});
    }
  }, [token]);

  async function loginWithCredentials(loginEmail: string, loginPassword: string) {
    setError(null);
    setActionMsg(null);
    const res = await fetch(`${API_BASE}/api/v1/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ email: loginEmail, password: loginPassword }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      setError(data.detail || "Authentication failed");
      return;
    }
    if (typeof window !== "undefined") window.sessionStorage.setItem("proofa11y_token", data.access_token);
    setToken(data.access_token);
    await loadDashboard(data.access_token);
  }

  async function handleAuth(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (mode === "login") {
      await loginWithCredentials(email, password);
      return;
    }
    const res = await fetch(`${API_BASE}/api/v1/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ email, password, full_name: fullName, organization_name: orgName }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      setError(data.detail || "Registration failed");
      return;
    }
    if (typeof window !== "undefined") window.sessionStorage.setItem("proofa11y_token", data.access_token);
    setToken(data.access_token);
    await loadDashboard(data.access_token);
  }

  async function startOrgScan(targetUrl: string) {
    setScanBusy(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/scans`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders(token) },
        credentials: "include",
        body: JSON.stringify({ target_url: targetUrl }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || "Could not launch scan");
      router.push(`/scans/${data.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not launch scan");
      setScanBusy(false);
    }
  }

  async function decideApproval(approvalId: string, decision: "APPROVED" | "REJECTED") {
    setError(null);
    setActionMsg(null);
    const res = await fetch(`${API_BASE}/api/v1/approvals/${approvalId}/decision`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Idempotency-Key": `ui-${approvalId}-${decision}-${Date.now()}`,
        ...authHeaders(token),
      },
      credentials: "include",
      body: JSON.stringify({ decision }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      setError(data.detail || "Approval decision failed");
      return;
    }
    setActionMsg(
      decision === "APPROVED"
        ? `Approved! PR Preview reference: ${data.external_ref}`
        : "Approval request rejected."
    );
    await loadDashboard(token);
  }

  if (dash) {
    const canWrite = dash.organization.role !== "VIEWER" || Boolean(profile?.is_superadmin);
    const initials = (profile?.full_name || dash.organization.name)
      .split(/\s+/)
      .slice(0, 2)
      .map((s) => s[0]?.toUpperCase() || "")
      .join("");

    return (
      <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
        {/* Org Header + Profile Pill */}
        <div className="surface-card flex flex-wrap items-center justify-between gap-4 rounded-[24px] p-6">
          <div>
            <h1 className="font-display text-3xl text-[var(--color-ink)]">{dash.organization.name}</h1>
            <p className="mt-1 text-sm text-[var(--color-ink-muted)]">
              Plan: <strong>{dash.organization.plan_tier}</strong> · Role:{" "}
              <strong>{profile?.is_superadmin ? "SUPERADMIN" : dash.organization.role}</strong> ·{" "}
              {canWrite ? "Full audit & approval access" : "Read-only viewer access"}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            {profile && (
              <div className="glass-pill flex items-center gap-2.5 rounded-full py-1.5 pl-1.5 pr-4">
                <span className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-[var(--color-brand)] text-xs font-bold text-white">
                  {initials || "U"}
                </span>
                <div className="leading-tight">
                  <p className="text-xs font-bold text-[var(--color-ink)]">
                    {profile.full_name}
                    {profile.is_superadmin ? " · Superadmin" : ""}
                  </p>
                  <p className="font-mono text-[10px] text-[var(--color-ink-muted)]">{profile.email}</p>
                </div>
              </div>
            )}
            <button
              type="button"
              onClick={async () => {
                await fetch(`${API_BASE}/api/v1/auth/logout`, { method: "POST", credentials: "include" });
                if (typeof window !== "undefined") window.sessionStorage.removeItem("proofa11y_token");
                setDash(null);
                setProfile(null);
                setAdminTelemetry(null);
                setOrgScans([]);
                setApprovals([]);
                setToken(null);
                setEmail("");
                setPassword("");
                setFullName("");
                setOrgName("");
                setError(null);
                setActionMsg(null);
              }}
              className="glass-pill rounded-full px-4 py-2 text-sm font-semibold text-[var(--color-ink)]"
            >
              Sign Out
            </button>
          </div>
        </div>

        {error && (
          <p role="alert" className="flex items-center gap-2 rounded-xl border border-[var(--color-danger)] bg-[var(--color-danger-soft)] px-4 py-3 text-xs font-semibold text-[var(--color-danger)]">
            <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
            {error}
          </p>
        )}
        {actionMsg && (
          <p role="status" className="flex items-center gap-2 rounded-xl border border-emerald-300 bg-[var(--color-ok-soft)] px-4 py-3 text-xs font-semibold text-[var(--color-ok)]">
            <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
            {actionMsg}
          </p>
        )}

        {/* Quick Run New Audit Bar */}
        <section className="surface-card rounded-[24px] p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-bold text-[var(--color-ink)]">Launch Live Audit</h2>
            {!canWrite && (
              <span className="rounded-full bg-[var(--color-warn-soft)] px-2.5 py-0.5 text-[11px] font-semibold text-[var(--color-warn)]">
                Read-only Viewer Role
              </span>
            )}
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (scanUrl.trim()) startOrgScan(scanUrl.trim());
            }}
            className="flex flex-col gap-2.5 sm:flex-row"
          >
            <label htmlFor="org-scan-url" className="sr-only">
              Website URL to audit
            </label>
            <input
              id="org-scan-url"
              type="url"
              required
              placeholder="https://example.com"
              value={scanUrl}
              onChange={(e) => setScanUrl(e.target.value)}
              className="flex-1 rounded-full border border-[var(--color-border-strong)] bg-white px-4 py-2 text-sm"
            />
            <button
              type="submit"
              disabled={scanBusy}
              className="btn-gloss inline-flex items-center justify-center gap-1.5 px-5 py-2 text-xs font-semibold"
            >
              <Play className="h-3.5 w-3.5" aria-hidden="true" />
              {scanBusy ? "Launching..." : "Run Audit"}
            </button>
          </form>
          <div className="flex flex-wrap gap-2 text-xs">
            <button
              type="button"
              disabled={scanBusy}
              onClick={() => startOrgScan(`${API_BASE}/demo-targets/bakery/index.html`)}
              className="glass-pill rounded-full px-3 py-1 font-semibold text-[var(--color-ink)] hover:scale-[1.02]"
            >
              + Audit Demo Bakery
            </button>
            <button
              type="button"
              disabled={scanBusy}
              onClick={() => startOrgScan(`${API_BASE}/demo-targets/nonprofit/index.html`)}
              className="glass-pill rounded-full px-3 py-1 font-semibold text-[var(--color-ink)] hover:scale-[1.02]"
            >
              + Audit Demo BN/EN Nonprofit
            </button>
          </div>
        </section>

        {/* Live Org Metrics */}
        <div className="grid gap-4 sm:grid-cols-3">
          {[
            ["Total Scans", dash.metrics.total_scans],
            ["Completed Scans", dash.metrics.completed_scans],
            ["Violations Detected", dash.metrics.total_violations_detected],
            ["Verified Patches", dash.metrics.verified_patches],
            ["Pending Approvals", dash.metrics.pending_approvals],
            ["LLM Cost (USD)", `$${dash.metrics.total_llm_cost_usd.toFixed(6)}`],
          ].map(([label, val]) => (
            <div key={String(label)} className="surface-card rounded-[20px] p-5">
              <p className="text-xs font-medium text-[var(--color-ink-muted)]">{label}</p>
              <p className="mt-1 text-2xl font-bold text-[var(--color-ink)]">{val}</p>
            </div>
          ))}
        </div>

        {/* Superadmin Platform Telemetry (ONLY visible to is_superadmin = true) */}
        {adminTelemetry && (
          <section className="surface-card rounded-[24px] border-2 border-[var(--color-brand)]/40 p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-bold text-[var(--color-ink)]">
                Platform Superadmin Telemetry (Global)
              </h2>
              <span className="rounded-full bg-[var(--color-brand-soft)] px-2.5 py-0.5 font-mono text-[10px] font-semibold text-[var(--color-brand)]">
                is_superadmin = TRUE
              </span>
            </div>
            <div className="grid gap-3 sm:grid-cols-4 text-xs">
              <div className="rounded-xl bg-[var(--color-surface-subtle)] p-3">
                <p className="text-[var(--color-ink-muted)]">Total Organizations</p>
                <p className="mt-1 text-xl font-bold text-[var(--color-ink)]">{adminTelemetry.organizations}</p>
              </div>
              <div className="rounded-xl bg-[var(--color-surface-subtle)] p-3">
                <p className="text-[var(--color-ink-muted)]">Global Scans</p>
                <p className="mt-1 text-xl font-bold text-[var(--color-ink)]">{adminTelemetry.total_scans}</p>
              </div>
              <div className="rounded-xl bg-[var(--color-surface-subtle)] p-3">
                <p className="text-[var(--color-ink-muted)]">Total Tokens (In / Out)</p>
                <p className="mt-1 font-mono text-sm font-bold text-[var(--color-ink)]">
                  {adminTelemetry.total_input_tokens} / {adminTelemetry.total_output_tokens}
                </p>
              </div>
              <div className="rounded-xl bg-[var(--color-surface-subtle)] p-3">
                <p className="text-[var(--color-ink-muted)]">Global LLM Spend / Cap</p>
                <p className="mt-1 font-mono text-sm font-bold text-[var(--color-ink)]">
                  ${adminTelemetry.total_estimated_cost_usd.toFixed(5)} / ${adminTelemetry.max_scan_llm_budget_usd}
                </p>
              </div>
            </div>
          </section>
        )}

        {/* Org Scans & Human Approval Queue */}
        <div className="grid gap-5 lg:grid-cols-2">
          <section className="surface-card rounded-[24px] p-5 space-y-3">
            <h2 className="text-base font-bold text-[var(--color-ink)]">
              Workspace Scans ({orgScans.length})
            </h2>
            {orgScans.length === 0 ? (
              <p className="rounded-xl bg-[var(--color-surface-subtle)] p-4 text-xs text-[var(--color-ink-muted)]">
                No scans yet for this workspace. Use the &ldquo;Launch Live Audit&rdquo; buttons above to run a real Playwright Chromium audit.
              </p>
            ) : (
              <ul className="space-y-2.5 text-xs">
                {orgScans.map((s) => (
                  <li
                    key={s.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-[var(--color-surface-subtle)] p-3"
                  >
                    <div className="min-w-0">
                      <p className="font-mono break-all font-semibold text-[var(--color-ink)]">{s.target_url}</p>
                      <p className="text-[var(--color-ink-muted)]">
                        {s.status} · Before {s.before_violation_count} &rarr; After {s.after_violation_count ?? "—"}
                      </p>
                    </div>
                    <Link
                      href={`/scans/${s.id}`}
                      className="font-semibold text-[var(--color-brand)] hover:underline"
                    >
                      Inspect &rarr;
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="surface-card rounded-[24px] p-5 space-y-3">
            <h2 className="text-base font-bold text-[var(--color-ink)]">
              Human Approval Queue ({approvals.length})
            </h2>
            {approvals.length === 0 ? (
              <p className="rounded-xl bg-[var(--color-surface-subtle)] p-4 text-xs text-[var(--color-ink-muted)]">
                Approval requests appear here automatically once a scan completes shadow-browser verification.
              </p>
            ) : (
              <ul className="space-y-2.5 text-xs">
                {approvals.map((a) => (
                  <li key={a.id} className="space-y-2 rounded-xl bg-[var(--color-surface-subtle)] p-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-mono font-semibold text-[var(--color-ink)]">
                        {a.action_type} · {a.payload.before_count ?? "?"} &rarr; {a.payload.after_count ?? "?"}
                      </span>
                      <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-[var(--color-brand)]">
                        {a.state}
                      </span>
                    </div>
                    {a.external_ref && (
                      <p className="font-mono text-[10px] text-[var(--color-ok)]">{a.external_ref}</p>
                    )}
                    {a.state === "PENDING_APPROVAL" && (
                      <div className="flex flex-wrap gap-2">
                        <button
                          type="button"
                          disabled={!canWrite}
                          onClick={() => decideApproval(a.id, "APPROVED")}
                          className="btn-gloss inline-flex items-center gap-1 px-3 py-1 text-[11px] font-semibold"
                        >
                          <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                          Approve PR Preview
                        </button>
                        <button
                          type="button"
                          disabled={!canWrite}
                          onClick={() => decideApproval(a.id, "REJECTED")}
                          className="inline-flex items-center gap-1 rounded-full border border-[var(--color-danger)] bg-[var(--color-danger-soft)] px-3 py-1 text-[11px] font-semibold text-[var(--color-danger)] disabled:opacity-50"
                        >
                          <XCircle className="h-3 w-3" aria-hidden="true" />
                          Reject
                        </button>
                        {!canWrite && (
                          <span className="self-center text-[10px] text-[var(--color-warn)]">
                            VIEWER cannot approve
                          </span>
                        )}
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6 px-4 py-12">
      <div className="surface-card mx-auto max-w-md rounded-[26px] p-7">
        <h1 className="font-display text-2xl text-[var(--color-ink)]">
          {mode === "register" ? "Create ProofA11y Workspace" : "Sign In to ProofA11y"}
        </h1>
        <p className="mt-1 text-xs text-[var(--color-ink-muted)]">
          Server-side Argon2id + HttpOnly JWT + RBAC enforced in FastAPI.
        </p>

        <form onSubmit={handleAuth} className="mt-5 space-y-4">
          {mode === "register" && (
            <>
              <div>
                <label htmlFor="full-name" className="block text-xs font-semibold">
                  Full Name
                </label>
                <input
                  id="full-name"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-[var(--color-border-strong)] bg-white px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label htmlFor="org-name" className="block text-xs font-semibold">
                  Organization Name
                </label>
                <input
                  id="org-name"
                  value={orgName}
                  onChange={(e) => setOrgName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-[var(--color-border-strong)] bg-white px-3 py-2 text-sm"
                />
              </div>
            </>
          )}
          <div>
            <label htmlFor="email" className="block text-xs font-semibold">
              Email Address
            </label>
            <input
              id="email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[var(--color-border-strong)] bg-white px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="password" className="block text-xs font-semibold">
              Password
            </label>
            <input
              id="password"
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[var(--color-border-strong)] bg-white px-3 py-2 text-sm"
            />
          </div>
          {error && (
            <p role="alert" className="text-xs text-[var(--color-danger)]">
              {error}
            </p>
          )}
          <button
            type="submit"
            className="btn-gloss w-full px-4 py-2.5 text-sm font-semibold"
          >
            {mode === "register" ? "Create Workspace" : "Sign In"}
          </button>
        </form>

        <button
          type="button"
          onClick={() => setMode(mode === "register" ? "login" : "register")}
          className="mt-4 w-full text-center text-xs font-semibold text-[var(--color-brand)] hover:underline"
        >
          {mode === "register" ? "Already have an account? Sign in" : "Need a workspace? Create one"}
        </button>
      </div>

      {/* Ready-to-Use Demo Accounts */}
      <section aria-labelledby="demo-accounts-heading" className="space-y-3">
        <div className="text-center">
          <h2 id="demo-accounts-heading" className="text-sm font-bold text-[var(--color-ink)]">
            Sample Demo Accounts (One-Click Sign In)
          </h2>
          <p className="text-xs text-[var(--color-ink-muted)]">
            Pre-seeded in the database for instant testing. Shared demo password:{" "}
            <code className="rounded bg-[var(--color-surface-subtle)] px-1.5 py-0.5 font-mono font-semibold text-[var(--color-ink)]">
              DemoPassword123!
            </code>
          </p>
        </div>

        <div className="grid gap-3 sm:grid-cols-3">
          {DEMO_ACCOUNTS.map((acct) => {
            const Icon = acct.icon;
            return (
              <div
                key={acct.email}
                className="surface-card lift flex flex-col justify-between rounded-[20px] p-4"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--color-brand-soft)] text-[var(--color-brand)]">
                      <Icon className="h-4 w-4" aria-hidden="true" />
                    </span>
                    <span className="font-mono text-[10px] font-semibold text-[var(--color-brand)]">
                      {acct.role}
                    </span>
                  </div>
                  <p className="mt-2.5 text-sm font-bold text-[var(--color-ink)]">{acct.name}</p>
                  <p className="text-[11px] text-[var(--color-ink-muted)]">{acct.org}</p>
                  <p className="mt-1.5 font-mono text-[10px] break-all text-[var(--color-ink-muted)]">
                    {acct.email}
                  </p>
                </div>
                <button
                  type="button"
                  disabled={demoBusy !== null}
                  onClick={async () => {
                    setDemoBusy(acct.email);
                    try {
                      await loginWithCredentials(acct.email, acct.password);
                    } finally {
                      setDemoBusy(null);
                    }
                  }}
                  className="btn-gloss mt-3 inline-flex w-full items-center justify-center gap-1 px-3 py-1.5 text-xs font-semibold"
                >
                  {demoBusy === acct.email ? "Signing in..." : "Sign in"}
                  <ArrowRight className="h-3 w-3" aria-hidden="true" />
                </button>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
