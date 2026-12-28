export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

export interface OklchResult {
  original_fg_hex: string;
  bg_hex: string;
  fixed_fg_hex: string;
  original_wcag_ratio: number;
  fixed_wcag_ratio: number;
  original_apca_lc: number;
  fixed_apca_lc: number;
  target_wcag_ratio: number;
  target_apca_lc: number;
  hue_drift_deg: number;
  oklab_delta_e: number;
  direction: "darken" | "lighten" | "unchanged";
  already_compliant: boolean;
  wcag_pass: boolean;
  apca_pass: boolean;
  apca_label: string;
  elapsed_ms: number;
}

export interface ScanEvent {
  seq: number;
  stage: string;
  status: string;
  message: string;
  meta: Record<string, unknown>;
  timestamp: string;
}

export interface OverlayRisk {
  vendor: string;
  evidence: string;
  risk: string;
  removal_steps: string[];
}

export interface PatchItem {
  id: string;
  patch_format: string;
  unified_diff: string;
  css_snippet: string;
  liquid_snippet: string;
  wordpress_snippet: string;
  rationale: string;
  oklch_metadata: OklchResult | null;
  confidence: number;
  verification_status: string;
  verification_runs: Array<{
    attempt_no: number;
    target_resolved: boolean;
    new_violations_count: number;
    cls_delta: number;
    accepted: boolean;
    telemetry: Record<string, unknown>;
  }>;
}

export interface ViolationItem {
  id: string;
  source_layer: string;
  wcag_sc: string;
  rule_id: string;
  severity: string;
  semantic_fingerprint: string;
  css_selector: string;
  dom_snippet: string;
  impact_summary: string;
  computed_styles: Record<string, unknown>;
  repair_route: string;
  status: string;
  patches: PatchItem[];
}

export interface ScanSummary {
  id: string;
  target_url: string;
  wcag_target: string;
  status: string;
  is_demo_target: boolean;
  detected_overlays: OverlayRisk[];
  before_violation_count: number;
  after_violation_count: number | null;
  before_screenshot_url: string | null;
  after_screenshot_url: string | null;
  before_mobile_screenshot_url: string | null;
  after_mobile_screenshot_url: string | null;
  keyboard_trace: {
    steps_sampled?: number;
    trap_detected?: boolean;
    occluded_count?: number;
    invisible_focus_count?: number;
    tab_sequence?: Array<{ tag: string; selector: string; text: string; outlineVisible: boolean; occluded: boolean }>;
  };
  reflow_metrics: {
    mobile_viewport_px?: number;
    scroll_width?: number;
    horizontal_overflow?: boolean;
  };
  events: ScanEvent[];
  error_message: string | null;
  duration_ms: number | null;
  created_at: string;
  completed_at: string | null;
  automated_coverage_note: string;
}

export interface ScanDetail extends ScanSummary {
  violations: ViolationItem[];
  guided_manual_checklist: Array<{
    id: string;
    title: string;
    tool: string;
    est_min: number;
    instructions: string;
  }>;
  evidence: {
    bundle_sha256: string;
    pdf_url: string;
    earl_url: string;
    automated_coverage_note: string;
    created_at: string;
  } | null;
  approval: {
    id: string;
    state: string;
    action_type: string;
    external_ref: string | null;
    decided_at: string | null;
  } | null;
}

export function absApiUrl(path: string | null): string {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${API_BASE}${path}`;
}

export async function createScan(targetUrl: string): Promise<{ id: string; status: string }> {
  const res = await fetch(`${API_BASE}/api/v1/scans`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ target_url: targetUrl }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Failed to start scan (${res.status})`);
  }
  return res.json();
}

export async function fetchScan(scanId: string): Promise<ScanDetail> {
  const res = await fetch(`${API_BASE}/api/v1/scans/${scanId}`, {
    cache: "no-store",
    credentials: "include",
  });
  if (!res.ok) throw new Error(`Scan fetch failed (${res.status})`);
  return res.json();
}

export async function fetchScans(): Promise<ScanSummary[]> {
  const res = await fetch(`${API_BASE}/api/v1/scans`, {
    cache: "no-store",
    credentials: "include",
  });
  if (!res.ok) return [];
  return res.json();
}

export async function solveOklch(
  fgHex: string,
  bgHex: string,
  fontPx = 16,
  fontWeight = 400
): Promise<OklchResult> {
  const res = await fetch(`${API_BASE}/api/v1/solve/oklch`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ fg_hex: fgHex, bg_hex: bgHex, font_px: fontPx, font_weight: fontWeight }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || "Contrast solve failed");
  }
  return res.json();
}

export async function testAdversarialRollback(scanId: string): Promise<{
  demo_label: string;
  faulty_patch_css: string;
  verification: {
    accepted: boolean;
    target_resolved: boolean;
    before_count: number;
    after_count: number;
    new_violations_count: number;
    cls_delta: number;
    reason: string;
  };
}> {
  const res = await fetch(`${API_BASE}/api/v1/scans/${scanId}/test-rollback`, {
    method: "POST",
    credentials: "include",
  });
  if (!res.ok) throw new Error("Rollback test failed");
  return res.json();
}

export function calculateIrsSec44NetMonthly(monthlyPriceUsd: number, eligible: boolean): number {
  if (!eligible) return monthlyPriceUsd;
  return Number((monthlyPriceUsd * 0.5).toFixed(2));
}
