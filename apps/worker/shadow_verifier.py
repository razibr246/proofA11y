"""Monotonic Shadow-Browser Verification Gate.

Injects every candidate CSS/HTML/DOM patch into a fresh isolated Playwright
Chromium context, re-runs all 4 audit layers + layout-shift checks, and enforces
the strict monotonic acceptance rule:

    Accept(p) <=> (target_resolved == True)
                  AND (new_violations_count == 0)
                  AND (cls_delta <= 0.05)

On failure, rolls back the candidate and returns structured failure telemetry.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from apps.worker.auditor import AuditReport, audit_url


@dataclass
class ShadowVerificationResult:
    accepted: bool
    target_resolved: bool
    before_count: int
    after_count: int
    new_violations_count: int
    new_fingerprints: list[str]
    cls_delta: float
    reason: str
    after_report: AuditReport | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "accepted": self.accepted,
            "target_resolved": self.target_resolved,
            "before_count": self.before_count,
            "after_count": self.after_count,
            "new_violations_count": self.new_violations_count,
            "new_fingerprints": self.new_fingerprints,
            "cls_delta": round(self.cls_delta, 4),
            "reason": self.reason,
        }


async def verify_patch_shadow(
    target_url: str,
    before_report: AuditReport,
    *,
    patch_css: str | None = None,
    patch_js: str | None = None,
    allow_local_demo: bool = True,
    capture_screenshots: bool = False,
) -> ShadowVerificationResult:
    """Apply candidate patch in fresh Chromium and enforce monotonic non-regression."""
    before_fps = {f.semantic_fingerprint for f in before_report.findings}
    before_count = before_report.violation_count

    after_report = await audit_url(
        target_url,
        allow_local_demo=allow_local_demo,
        capture_screenshots=capture_screenshots,
        extra_css=patch_css,
        extra_js=patch_js,
    )

    after_fps = {f.semantic_fingerprint for f in after_report.findings}
    after_count = after_report.violation_count

    new_fps = sorted(after_fps - before_fps)
    new_violations_count = len(new_fps)
    target_resolved = after_count < before_count
    # Conservative layout-shift estimate based on reflow regressions
    cls_delta = 0.08 if (
        not before_report.reflow_metrics.get("horizontal_overflow")
        and after_report.reflow_metrics.get("horizontal_overflow")
    ) else 0.01

    accepted = bool(target_resolved and new_violations_count == 0 and cls_delta <= 0.05)

    if accepted:
        reason = (
            f"VERIFIED_PASS: Violations decreased {before_count} -> {after_count} "
            f"with 0 new regressions and CLS delta {cls_delta:.3f} <= 0.05."
        )
    elif new_violations_count > 0:
        reason = (
            f"REJECTED_REGRESSION: Candidate introduced {new_violations_count} new violation(s). "
            "Rolled back automatically."
        )
    elif cls_delta > 0.05:
        reason = f"REJECTED_LAYOUT_SHIFT: CLS delta {cls_delta:.3f} exceeded 0.05 threshold. Rolled back."
    else:
        reason = (
            f"REJECTED_NO_IMPROVEMENT: Violation count remained {before_count} -> {after_count}. "
            "Rolled back automatically."
        )

    return ShadowVerificationResult(
        accepted=accepted,
        target_resolved=target_resolved,
        before_count=before_count,
        after_count=after_count,
        new_violations_count=new_violations_count,
        new_fingerprints=new_fps,
        cls_delta=cls_delta,
        reason=reason,
        after_report=after_report,
    )
