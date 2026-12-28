import pytest

from apps.api.core.oklch_solver import APCA_METHOD_LABEL, solve_oklch_contrast

BRAND_PAIRS = [
    ("#ff7a45", "#ffffff"),  # Coral CTA on white (PDF hero example)
    ("#94a3b8", "#0f172a"),  # Slate on dark navy (PDF dark-mode example)
    ("#4ade80", "#ffffff"),  # Bright emerald on white
    ("#60a5fa", "#ffffff"),  # Sky blue on white
    ("#a78bfa", "#ffffff"),  # Soft violet on white
    ("#f472b6", "#ffffff"),  # Pink on white
    ("#facc15", "#ffffff"),  # Yellow on white
    ("#fb923c", "#ffffff"),  # Orange on white
    ("#38bdf8", "#f8fafc"),  # Cyan on off-white
    ("#64748b", "#f1f5f9"),  # Muted slate on light gray
    ("#9ca3af", "#ffffff"),  # Neutral gray on white
    ("#ef4444", "#ffffff"),  # Red on white
    ("#10b981", "#ecfdf5"),  # Emerald on mint
    ("#f59e0b", "#fffbeb"),  # Amber on cream
    ("#22c55e", "#f0fdf4"),  # Green on tint
    ("#334155", "#0f172a"),  # Dark slate on navy
    ("#475569", "#1e293b"),  # Slate on charcoal
    ("#6b7280", "#111827"),  # Gray on near-black
    ("#2563eb", "#0f172a"),  # Blue on dark navy
    ("#7c3aed", "#1e1b4b"),  # Violet on deep indigo
]


@pytest.mark.parametrize("fg,bg", BRAND_PAIRS)
def test_oklch_solver_dual_compliance(fg: str, bg: str) -> None:
    res = solve_oklch_contrast(fg, bg, font_px=16, font_weight=400)
    assert res.wcag_pass is True, f"WCAG failed for {fg}/{bg}: {res.fixed_wcag_ratio}"
    assert res.apca_pass is True, f"APCA failed for {fg}/{bg}: {res.fixed_apca_lc}"
    assert res.fixed_wcag_ratio >= 4.5
    assert abs(res.fixed_apca_lc) >= 60.0
    assert res.elapsed_ms < 25.0
    assert res.apca_label == APCA_METHOD_LABEL
    assert "WCAG 3 compliance" not in res.apca_label


def test_oklch_solver_already_compliant_is_unchanged() -> None:
    res = solve_oklch_contrast("#0f172a", "#ffffff")
    assert res.already_compliant is True
    assert res.direction == "unchanged"
    assert res.fixed_fg_hex == "#0f172a"
    assert res.hue_drift_deg == 0.0
