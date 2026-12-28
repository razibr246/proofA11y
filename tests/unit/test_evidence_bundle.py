import hashlib
import json
from pathlib import Path

from apps.api.core.evidence import generate_evidence_bundle


def test_evidence_bundle_sha256_and_honest_disclaimer(tmp_path: Path) -> None:
    result = generate_evidence_bundle(
        scan_id="test-scan-001",
        target_url="https://example.org",
        wcag_target="WCAG22AA",
        before_count=10,
        after_count=2,
        detected_overlays=[{"vendor": "UserWay", "risk": "Mock risk"}],
        violations=[
            {
                "source_layer": "AXE_CORE",
                "wcag_sc": "1.4.3",
                "rule_id": "color-contrast",
                "severity": "SERIOUS",
                "semantic_fingerprint": "abc123",
                "status": "PATCHED_VERIFIED",
            }
        ],
        patches=[{"patch_format": "CSS_TOKEN", "verification_status": "VERIFIED_PASS"}],
        keyboard_trace={"steps_sampled": 6, "trap_detected": False},
        reflow_metrics={"horizontal_overflow": False, "scroll_width": 320},
        output_dir=tmp_path,
    )

    earl_path = Path(result["earl_path"])
    pdf_path = Path(result["pdf_path"])
    assert earl_path.exists()
    assert pdf_path.exists()
    assert pdf_path.stat().st_size > 1000

    earl_bytes = earl_path.read_bytes()
    actual_sha = hashlib.sha256(earl_bytes).hexdigest()
    assert actual_sha == result["bundle_sha256"]

    earl_data = json.loads(earl_bytes.decode("utf-8"))
    raw_text = json.dumps(earl_data).lower()
    assert "30%–57%" in earl_data["automatedCoverageNotice"]
    assert "100% ada compliant" not in raw_text
    assert "100% wcag compliant" not in raw_text
