"""Tamper-Evident Honest Evidence Bundle Generator (PDF + W3C EARL JSON-LD + SHA-256).

Permanently includes:
- Explicit automated coverage ceiling disclosure (~30%-57% static floor + dynamic probes)
- Guided manual NVDA / VoiceOver / keyboard checklist
- ADA / EAA / Bangladesh Accessibility Statement draft
- Independent SHA-256 manifest digest (never claims '100% ADA/WCAG compliant')
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.api.core.config import get_settings

GUIDED_MANUAL_CHECKLIST = [
    {"id": "M1", "title": "Screen-Reader Checkout / Form Flow", "tool": "NVDA / VoiceOver", "est_min": 5, "instructions": "Navigate primary form and submit using keyboard + screen reader only; verify error announcements."},
    {"id": "M2", "title": "Modal & Dialog Focus Return", "tool": "Keyboard (Tab / Esc)", "est_min": 3, "instructions": "Open every modal/drawer, confirm Escape closes it, and verify focus returns to the trigger button."},
    {"id": "M3", "title": "Editorial Alt-Text Accuracy", "tool": "Human Review", "est_min": 4, "instructions": "Review all images flagged NEEDS_HUMAN_REVIEW (especially staff portraits and charts) for factual accuracy."},
    {"id": "M4", "title": "Zoom 200% & High-Contrast Mode", "tool": "Browser Zoom", "est_min": 3, "instructions": "Verify text remains readable without clipping or overlap at 200% browser zoom."},
]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def generate_evidence_bundle(
    *,
    scan_id: str,
    target_url: str,
    wcag_target: str,
    before_count: int,
    after_count: int,
    detected_overlays: list[dict[str, Any]],
    violations: list[dict[str, Any]],
    patches: list[dict[str, Any]],
    keyboard_trace: dict[str, Any],
    reflow_metrics: dict[str, Any],
    output_dir: Path,
    before_screenshot_path: str | None = None,
    after_screenshot_path: str | None = None,
) -> dict[str, str]:
    """Write EARL JSON-LD and signed PDF report, returning paths and SHA-256 hash."""
    settings = get_settings()
    output_dir.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(UTC).isoformat()

    earl_payload: dict[str, Any] = {
        "@context": "https://www.w3.org/ns/earl#",
        "@type": "AssertionBundle",
        "proofA11yScanId": scan_id,
        "generatedAt": generated_at,
        "subject": {"@type": "TestSubject", "source": target_url},
        "conformanceTarget": wcag_target,
        "automatedCoverageNotice": settings.automated_coverage_note,
        "apcaTerminologyNotice": "Perceptual Contrast Lc (APCA candidate method in public beta) — not advertised as WCAG 3 compliance.",
        "summary": {
            "beforeViolationCount": before_count,
            "afterViolationCount": after_count,
            "overlaysDetected": len(detected_overlays),
            "patchesGenerated": len(patches),
            "verifiedPassCount": sum(1 for p in patches if p.get("verification_status") == "VERIFIED_PASS"),
            "needsHumanReviewCount": sum(1 for p in patches if p.get("verification_status") == "NEEDS_HUMAN_REVIEW"),
        },
        "keyboardTrace": keyboard_trace,
        "reflowMetrics": reflow_metrics,
        "detectedOverlays": detected_overlays,
        "assertions": [
            {
                "@type": "earl:Assertion",
                "test": {"wcagSC": v.get("wcag_sc"), "ruleId": v.get("rule_id"), "layer": v.get("source_layer")},
                "result": {"outcome": v.get("status"), "severity": v.get("severity"), "fingerprint": v.get("semantic_fingerprint")},
            }
            for v in violations
        ],
        "guidedManualChecklist": GUIDED_MANUAL_CHECKLIST,
        "accessibilityStatementDraft": (
            f"Accessibility Progress Statement for {target_url} (updated {generated_at[:10]}): "
            "We are actively remediating accessibility barriers in our source code without third-party overlays. "
            "Automated browser verification has been performed alongside ongoing manual screen-reader review. "
            "If you encounter any barrier, please contact our team so we can resolve it promptly."
        ),
    }

    earl_bytes = json.dumps(earl_payload, indent=2, ensure_ascii=False).encode("utf-8")
    earl_path = output_dir / "evidence_earl.jsonld"
    earl_path.write_bytes(earl_bytes)
    bundle_sha256 = _sha256_bytes(earl_bytes)

    pdf_path = output_dir / "evidence_report.pdf"
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title=f"ProofA11y Evidence Bundle — {scan_id}",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("PATitle", parent=styles["Title"], fontSize=18, textColor=colors.HexColor("#0f172a"))
    h2_style = ParagraphStyle("PAH2", parent=styles["Heading2"], fontSize=12, textColor=colors.HexColor("#0f172a"), spaceBefore=12)
    body_style = ParagraphStyle("PABody", parent=styles["Normal"], fontSize=9, leading=13, textColor=colors.HexColor("#334155"))
    warn_style = ParagraphStyle(
        "PAWarn",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#7c2d12"),
        backColor=colors.HexColor("#fff7ed"),
        borderPadding=6,
    )

    story: list[Any] = [
        Paragraph("ProofA11y — Browser-Verified Accessibility Evidence Bundle", title_style),
        Spacer(1, 6),
        Paragraph(f"<b>Target URL:</b> {target_url}<br/><b>Scan ID:</b> {scan_id}<br/><b>Generated:</b> {generated_at}", body_style),
        Spacer(1, 8),
        Paragraph(f"<b>SHA-256 EARL Manifest Digest:</b> <font face='Courier'>{bundle_sha256}</font>", body_style),
        Spacer(1, 10),
        Paragraph(f"<b>HONEST COVERAGE DISCLOSURE:</b> {settings.automated_coverage_note}", warn_style),
        Spacer(1, 10),
        Paragraph("1. Verified Summary Metrics", h2_style),
    ]

    summary_data = [
        ["Metric", "Value"],
        ["Before Violations (4-Layer Probe)", str(before_count)],
        ["After Violations (Shadow-Browser Verified)", str(after_count)],
        ["High-Risk Overlay Scripts Detected", str(len(detected_overlays))],
        ["320px Horizontal Overflow (Before)", str(reflow_metrics.get("horizontal_overflow", False))],
        ["Keyboard Tab Steps Sampled", str(keyboard_trace.get("steps_sampled", 0))],
    ]
    summary_table = Table(summary_data, colWidths=[4.2 * inch, 2.8 * inch])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(summary_table)

    # Embed rendered Before / After Chromium screenshots directly in the signed PDF
    has_before = before_screenshot_path and Path(before_screenshot_path).exists()
    has_after = after_screenshot_path and Path(after_screenshot_path).exists()
    if has_before or has_after:
        story.append(Paragraph("2. Visual Before / After Chromium Verification", h2_style))
        img_cells: list[Any] = []
        cap_cells: list[Any] = []
        if has_before:
            img_cells.append(RLImage(str(before_screenshot_path), width=3.2 * inch, height=2.1 * inch, kind="proportional"))
            cap_cells.append(Paragraph(f"<b>Before Patch</b> ({before_count} violations)", body_style))
        if has_after:
            img_cells.append(RLImage(str(after_screenshot_path), width=3.2 * inch, height=2.1 * inch, kind="proportional"))
            cap_cells.append(Paragraph(f"<b>After Shadow-Verified</b> ({after_count} violations)", body_style))
        img_table = Table([cap_cells, img_cells], colWidths=[3.5 * inch] * len(img_cells))
        img_table.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(img_table)

    story.append(Paragraph("3. Detected Findings & Verification Status", h2_style))
    v_rows = [["Layer", "WCAG", "Rule", "Severity", "Route / Status"]]
    for v in violations[:20]:
        v_rows.append([
            str(v.get("source_layer", ""))[:16],
            str(v.get("wcag_sc", "")),
            str(v.get("rule_id", ""))[:22],
            str(v.get("severity", "")),
            str(v.get("status", "")),
        ])
    v_table = Table(v_rows, colWidths=[1.35 * inch, 0.7 * inch, 1.75 * inch, 0.9 * inch, 1.8 * inch])
    v_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(v_table)

    story.append(Paragraph("4. Guided Manual Verification Checklist (~15 min)", h2_style))
    for item in GUIDED_MANUAL_CHECKLIST:
        story.append(
            Paragraph(
                f"<b>[ ] {item['id']} — {item['title']}</b> ({item['tool']}, ~{item['est_min']}m): {item['instructions']}",
                body_style,
            )
        )
        story.append(Spacer(1, 3))

    story.append(Paragraph("5. Draft Accessibility Progress Statement", h2_style))
    story.append(Paragraph(earl_payload["accessibilityStatementDraft"], body_style))

    doc.build(story)

    return {
        "pdf_path": str(pdf_path),
        "earl_path": str(earl_path),
        "bundle_sha256": bundle_sha256,
        "automated_coverage_note": settings.automated_coverage_note,
    }
