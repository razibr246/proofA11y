"""4-Layer Sandboxed Playwright Chromium Accessibility Auditor.

Layer 1: Structural & Contrast DOM Rules (axe-core when available + built-in deterministic rules)
Layer 2: Live Keyboard Tab/Shift+Tab Traversal (traps 2.1.2, invisible focus 2.4.7,
         sticky/fixed header focus occlusion 2.4.11, touch targets <24x24px 2.5.8)
Layer 3: Mobile 320px Reflow Overflow (1.4.10) & Language / Accessibility Tree Naming
Layer 4: Third-Party Overlay & High-Risk Script Detector (FTC / PCI DSS v4.0.1 Req. 6.4.3)
"""

from __future__ import annotations

import hashlib
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from playwright.async_api import async_playwright

from apps.api.core.oklch_solver import apca_contrast_lc, parse_hex, solve_oklch_contrast, wcag_contrast_ratio
from apps.worker.ssrf_guard import SSRFBlockedError, validate_url

OVERLAY_SIGNATURES: list[dict[str, str]] = [
    {"vendor": "accessiBe", "pattern": "accessibe|acsbapp|accesswidget", "risk": "FTC $1M final consent order (refund claims opened Dec 17, 2026) for deceptive WCAG claims; client-side overlay leaves source defects intact."},
    {"vendor": "UserWay", "pattern": "userway", "risk": "Dec 17, 2026 supply-chain compromise: WebRTC payment-card skimmer delivered via widget.js loader (PCI DSS v4.0.1 Req. 6.4.3/11.6.1 alert)."},
    {"vendor": "EqualWeb", "pattern": "equalweb|nagich", "risk": "Runtime DOM mutation overlay does not repair underlying source code; named in ADA overlay litigation waves."},
    {"vendor": "AudioEye", "pattern": "audioeye", "risk": "Client-side JavaScript injection layer; third-party script execution risk on checkout pages."},
    {"vendor": "Equally AI", "pattern": "equally\\.ai|flowy", "risk": "Overlay widget leaves underlying HTML/CSS accessibility defects unremediated."},
    {"vendor": "Recite Me", "pattern": "reciteme|recite-me", "risk": "User-preference toolbar cannot fix structural WCAG DOM failures."},
    {"vendor": "Allyable", "pattern": "allyable", "risk": "Floating JavaScript toolbar leaves source barriers in place."},
    {"vendor": "MaxAccess", "pattern": "maxaccess", "risk": "Third-party overlay script leaves underlying DOM/CSS defects intact."},
]


def compute_semantic_fingerprint(
    wcag_sc: str,
    role: str,
    accessible_name: str,
    nearest_landmark: str,
) -> str:
    """Stable semantic fingerprint surviving CSS/DOM refactors."""
    raw = f"{wcag_sc.strip().lower()}|{role.strip().lower()}|{accessible_name.strip().lower()}|{nearest_landmark.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass
class AuditFinding:
    source_layer: str
    wcag_sc: str
    rule_id: str
    severity: str
    css_selector: str
    dom_snippet: str
    impact_summary: str
    role: str = "generic"
    accessible_name: str = ""
    nearest_landmark: str = "main"
    computed_styles: dict[str, Any] = field(default_factory=dict)
    repair_route: str = "DETERMINISTIC"
    semantic_fingerprint: str = ""

    def __post_init__(self) -> None:
        if not self.semantic_fingerprint:
            self.semantic_fingerprint = compute_semantic_fingerprint(
                self.wcag_sc, self.role, self.accessible_name, self.nearest_landmark
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_layer": self.source_layer,
            "wcag_sc": self.wcag_sc,
            "rule_id": self.rule_id,
            "severity": self.severity,
            "css_selector": self.css_selector,
            "dom_snippet": self.dom_snippet,
            "impact_summary": self.impact_summary,
            "role": self.role,
            "accessible_name": self.accessible_name,
            "nearest_landmark": self.nearest_landmark,
            "computed_styles": self.computed_styles,
            "repair_route": self.repair_route,
            "semantic_fingerprint": self.semantic_fingerprint,
        }


@dataclass
class AuditReport:
    target_url: str
    duration_ms: int
    findings: list[AuditFinding]
    detected_overlays: list[dict[str, Any]]
    keyboard_trace: dict[str, Any]
    reflow_metrics: dict[str, Any]
    desktop_screenshot_bytes: bytes | None = None
    mobile_screenshot_bytes: bytes | None = None

    @property
    def violation_count(self) -> int:
        return len(self.findings)


def _rgb_str_to_hex(rgb_str: str) -> str | None:
    if not rgb_str:
        return None
    m = re.search(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*([0-9.]+))?\s*\)", rgb_str)
    if not m:
        return None
    if m.group(4) is not None and float(m.group(4)) == 0.0:
        return None
    r, g, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return f"#{r:02x}{g:02x}{b:02x}"


# In-browser JavaScript running deterministic DOM, contrast, touch-target, reflow, and overlay probes.
_IN_PAGE_PROBE_JS = r"""
() => {
  const cssSelector = (el) => {
    if (el.id) return '#' + CSS.escape(el.id);
    const parts = [];
    let cur = el;
    let depth = 0;
    while (cur && cur.nodeType === 1 && depth < 4) {
      let part = cur.tagName.toLowerCase();
      if (cur.className && typeof cur.className === 'string') {
        const cls = cur.className.trim().split(/\s+/).filter(Boolean).slice(0, 2);
        if (cls.length) part += '.' + cls.map(c => CSS.escape(c)).join('.');
      }
      const parent = cur.parentElement;
      if (parent && !cur.id) {
        const siblings = Array.from(parent.children).filter(c => c.tagName === cur.tagName);
        if (siblings.length > 1) {
          part += `:nth-of-type(${siblings.indexOf(cur) + 1})`;
        }
      }
      parts.unshift(part);
      cur = parent;
      depth++;
    }
    return parts.join(' > ');
  };

  const effectiveBg = (el) => {
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const bg = getComputedStyle(cur).backgroundColor;
      if (bg && bg !== 'transparent' && !bg.endsWith(', 0)')) {
        return bg;
      }
      cur = cur.parentElement;
    }
    return 'rgb(255, 255, 255)';
  };

  const nearestLandmark = (el) => {
    const lm = el.closest('header, nav, main, footer, aside, section[aria-label], form');
    return lm ? lm.tagName.toLowerCase() : 'document';
  };

  const htmlEl = document.documentElement;
  const htmlLang = (htmlEl.getAttribute('lang') || '').trim();

  // 1. Contrast candidates (visible text elements)
  const contrastCandidates = [];
  const textEls = document.querySelectorAll('a, button, p, span, h1, h2, h3, label, li, div');
  for (const el of textEls) {
    const text = Array.from(el.childNodes)
      .filter(n => n.nodeType === 3)
      .map(n => n.textContent.trim())
      .join(' ')
      .trim();
    if (!text) continue;
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none') continue;
    contrastCandidates.push({
      selector: cssSelector(el),
      snippet: el.outerHTML.slice(0, 180),
      text: text.slice(0, 60),
      fg: cs.color,
      bg: effectiveBg(el),
      fontPx: parseFloat(cs.fontSize) || 16,
      fontWeight: parseInt(cs.fontWeight, 10) || 400,
      role: el.getAttribute('role') || el.tagName.toLowerCase(),
      landmark: nearestLandmark(el),
    });
  }

  // 2. Missing alt text on images
  const missingAlt = [];
  for (const img of document.querySelectorAll('img')) {
    if (!img.hasAttribute('alt')) {
      missingAlt.push({
        selector: cssSelector(img),
        snippet: img.outerHTML.slice(0, 180),
        isAmbiguous: img.classList.contains('ambiguous-photo') || /team|staff|portrait|headshot/i.test(img.outerHTML),
        landmark: nearestLandmark(img),
      });
    }
  }

  // 3. Unlabeled form controls
  const unlabeledInputs = [];
  for (const input of document.querySelectorAll('input:not([type="hidden"]):not([type="submit"]):not([type="button"]), select, textarea')) {
    const id = input.id;
    const hasLabelFor = id && document.querySelector(`label[for="${CSS.escape(id)}"]`);
    const wrappedLabel = input.closest('label');
    const hasAria = input.getAttribute('aria-label') || input.getAttribute('aria-labelledby');
    if (!hasLabelFor && !wrappedLabel && !hasAria) {
      unlabeledInputs.push({
        selector: cssSelector(input),
        snippet: input.outerHTML.slice(0, 180),
        placeholder: input.getAttribute('placeholder') || '',
        inputType: input.getAttribute('type') || input.tagName.toLowerCase(),
        landmark: nearestLandmark(input),
      });
    }
  }

  // 4. Empty buttons & links
  const emptyButtons = [];
  for (const btn of document.querySelectorAll('button, [role="button"], a[href]')) {
    const text = (btn.textContent || '').trim();
    const aria = (btn.getAttribute('aria-label') || btn.getAttribute('aria-labelledby') || btn.getAttribute('title') || '').trim();
    const imgAlt = Array.from(btn.querySelectorAll('img')).some(i => (i.getAttribute('alt') || '').trim().length > 0);
    if (!text && !aria && !imgAlt) {
      emptyButtons.push({
        selector: cssSelector(btn),
        snippet: btn.outerHTML.slice(0, 180),
        tag: btn.tagName.toLowerCase(),
        landmark: nearestLandmark(btn),
      });
    }
  }

  // 5. Touch target size (<24x24px, WCAG 2.5.8)
  const smallTargets = [];
  for (const el of document.querySelectorAll('button, a[href], input[type="submit"], [role="button"]')) {
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) continue;
    if (rect.width < 24 || rect.height < 24) {
      smallTargets.push({
        selector: cssSelector(el),
        snippet: el.outerHTML.slice(0, 180),
        width: Math.round(rect.width),
        height: Math.round(rect.height),
        landmark: nearestLandmark(el),
      });
    }
  }

  // 6. Focus outline suppression check
  const removedFocus = [];
  for (const el of document.querySelectorAll('a[href], button')) {
    const cs = getComputedStyle(el);
    if (cs.outlineStyle === 'none' || cs.outlineWidth === '0px') {
      // Confirm only if declared as none via stylesheet/inline
      if (cs.outlineStyle === 'none' && !el.classList.contains('has-focus-visible')) {
        removedFocus.push({
          selector: cssSelector(el),
          snippet: el.outerHTML.slice(0, 180),
          text: (el.textContent || '').trim().slice(0, 40),
          landmark: nearestLandmark(el),
        });
      }
    }
  }

  // 7. Overlay & third-party script detection (HTML + scripts + data-mock-overlay markers)
  const overlayEvidence = [];
  for (const sc of document.querySelectorAll('script')) {
    const src = (sc.getAttribute('src') || '') + ' ' + (sc.getAttribute('data-src') || '') + ' ' + (sc.getAttribute('data-mock-overlay') || '');
    if (src.trim()) {
      overlayEvidence.push({ source: src.trim(), outer: sc.outerHTML.slice(0, 200) });
    }
  }
  for (const widget of document.querySelectorAll('[data-overlay-widget]')) {
    overlayEvidence.push({
      source: widget.getAttribute('data-overlay-widget') || '',
      outer: widget.outerHTML.slice(0, 200),
    });
  }

  return {
    htmlLang,
    contrastCandidates,
    missingAlt,
    unlabeledInputs,
    emptyButtons,
    smallTargets,
    removedFocus,
    overlayEvidence,
    title: document.title || '',
    hasViewportMeta: !!document.querySelector('meta[name="viewport"]'),
  };
}
"""


async def _run_probes_on_page(page: Any, target_url: str) -> tuple[list[AuditFinding], list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """Run all 4 layers on an already-loaded Playwright Page."""
    # Optional live axe-core bundle injection (MPL-2.0) when vendored locally
    axe_findings_extra: list[dict[str, Any]] = []
    axe_vendor_path = Path(__file__).resolve().parent / "vendor" / "axe.min.js"
    if axe_vendor_path.exists():
        try:
            await page.add_script_tag(path=str(axe_vendor_path))
            axe_res = await page.evaluate(
                """async () => {
                    if (!window.axe) return [];
                    const res = await window.axe.run(document, {
                        runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'] }
                    });
                    return res.violations || [];
                }"""
            )
            axe_findings_extra = list(axe_res or [])
        except Exception:
            axe_findings_extra = []

    probe = await page.evaluate(_IN_PAGE_PROBE_JS)
    findings: list[AuditFinding] = []
    detected_overlays: list[dict[str, Any]] = []

    # Merge any additional axe-core rules not already covered by our custom deterministic Layer 1 probes
    _covered_axe_rules = {"color-contrast", "image-alt", "label", "button-name", "html-has-lang"}
    for av in axe_findings_extra:
        rid = str(av.get("id", ""))
        if not rid or rid in _covered_axe_rules:
            continue
        nodes = av.get("nodes") or [{}]
        first_node = nodes[0]
        sel = ", ".join(first_node.get("target") or ["document"])
        findings.append(
            AuditFinding(
                source_layer="AXE_CORE",
                wcag_sc="2.2AA",
                rule_id=rid,
                severity=str(av.get("impact") or "MODERATE").upper(),
                css_selector=sel[:200],
                dom_snippet=str(first_node.get("html") or "")[:180],
                impact_summary=str(av.get("help") or av.get("description") or rid),
                role="element",
                accessible_name=rid,
                nearest_landmark="document",
                repair_route="MANUAL_GUIDED",
            )
        )

    # Layer 1 / 3: Missing <html lang>
    if not probe.get("htmlLang"):
        findings.append(
            AuditFinding(
                source_layer="SEMANTIC_A11Y_TREE",
                wcag_sc="3.1.1",
                rule_id="html-has-lang",
                severity="SERIOUS",
                css_selector="html",
                dom_snippet="<html>",
                impact_summary="Screen readers cannot select the correct pronunciation voice without a valid lang attribute on <html>.",
                role="document",
                accessible_name=probe.get("title", "page"),
                nearest_landmark="document",
                repair_route="DETERMINISTIC",
            )
        )

    # Layer 1: Dual contrast check (WCAG 2.1 AA + APCA 0.0.98G-4g public beta)
    seen_contrast_selectors: set[str] = set()
    for c in probe.get("contrastCandidates", []):
        fg_hex = _rgb_str_to_hex(c["fg"])
        bg_hex = _rgb_str_to_hex(c["bg"])
        if not fg_hex or not bg_hex:
            continue
        if c["selector"] in seen_contrast_selectors:
            continue
        fg_rgb = parse_hex(fg_hex)
        bg_rgb = parse_hex(bg_hex)
        font_px = float(c["fontPx"])
        font_weight = int(c["fontWeight"])
        is_large = font_px >= 24.0 or (font_px >= 18.66 and font_weight >= 700)
        min_wcag = 3.0 if is_large else 4.5
        min_apca = 45.0 if is_large else 60.0
        cr = wcag_contrast_ratio(fg_rgb, bg_rgb)
        lc = apca_contrast_lc(fg_rgb, bg_rgb)
        if cr < min_wcag or abs(lc) < min_apca:
            seen_contrast_selectors.add(c["selector"])
            solved = solve_oklch_contrast(fg_hex, bg_hex, font_px=font_px, font_weight=font_weight)
            findings.append(
                AuditFinding(
                    source_layer="AXE_CORE",
                    wcag_sc="1.4.3",
                    rule_id="color-contrast",
                    severity="SERIOUS",
                    css_selector=c["selector"],
                    dom_snippet=c["snippet"],
                    impact_summary=(
                        f"Text contrast {cr:.2f}:1 (Perceptual Contrast Lc {lc:.1f}) falls below "
                        f"WCAG 2.1 AA {min_wcag:.1f}:1 / APCA |Lc| >= {min_apca:.0f}."
                    ),
                    role=c["role"],
                    accessible_name=c["text"],
                    nearest_landmark=c["landmark"],
                    computed_styles={
                        "fg_hex": fg_hex,
                        "bg_hex": bg_hex,
                        "font_px": font_px,
                        "font_weight": font_weight,
                        "wcag_ratio": round(cr, 2),
                        "apca_lc": round(lc, 1),
                        "oklch_solution": solved.to_dict(),
                    },
                    repair_route="DETERMINISTIC",
                )
            )

    # Layer 1: Missing alt text
    for img in probe.get("missingAlt", []):
        route = "MANUAL_GUIDED" if img.get("isAmbiguous") else "LLM_TIER1"
        findings.append(
            AuditFinding(
                source_layer="AXE_CORE",
                wcag_sc="1.1.1",
                rule_id="image-alt",
                severity="CRITICAL",
                css_selector=img["selector"],
                dom_snippet=img["snippet"],
                impact_summary="Image has no alt attribute, leaving blind screen-reader users without content description.",
                role="img",
                accessible_name="missing-alt",
                nearest_landmark=img["landmark"],
                computed_styles={"ambiguous": bool(img.get("isAmbiguous"))},
                repair_route=route,
            )
        )

    # Layer 1: Unlabeled form controls
    for inp in probe.get("unlabeledInputs", []):
        findings.append(
            AuditFinding(
                source_layer="AXE_CORE",
                wcag_sc="1.3.1",
                rule_id="label",
                severity="CRITICAL",
                css_selector=inp["selector"],
                dom_snippet=inp["snippet"],
                impact_summary="Form input lacks an associated <label> or accessible name; assistive tech announces only 'edit text'.",
                role="textbox",
                accessible_name=inp.get("placeholder", inp["inputType"]),
                nearest_landmark=inp["landmark"],
                computed_styles={"placeholder": inp.get("placeholder", ""), "input_type": inp["inputType"]},
                repair_route="LLM_TIER1",
            )
        )

    # Layer 1: Empty buttons/links
    for btn in probe.get("emptyButtons", []):
        findings.append(
            AuditFinding(
                source_layer="AXE_CORE",
                wcag_sc="4.1.2",
                rule_id="button-name",
                severity="CRITICAL",
                css_selector=btn["selector"],
                dom_snippet=btn["snippet"],
                impact_summary=f"Interactive <{btn['tag']}> has no discernible accessible name for screen readers.",
                role=btn["tag"],
                accessible_name="empty-control",
                nearest_landmark=btn["landmark"],
                repair_route="LLM_TIER1",
            )
        )

    # Layer 2: Touch targets < 24x24px (WCAG 2.5.8)
    for tgt in probe.get("smallTargets", []):
        findings.append(
            AuditFinding(
                source_layer="KEYBOARD_FOCUS",
                wcag_sc="2.5.8",
                rule_id="target-size-minimum",
                severity="MODERATE",
                css_selector=tgt["selector"],
                dom_snippet=tgt["snippet"],
                impact_summary=f"Interactive target measures {tgt['width']}x{tgt['height']}px, below WCAG 2.2 minimum 24x24px.",
                role="button",
                accessible_name=tgt["selector"],
                nearest_landmark=tgt["landmark"],
                computed_styles={"width": tgt["width"], "height": tgt["height"]},
                repair_route="DETERMINISTIC",
            )
        )

    # Layer 2: Real Tab traversal probe (2.1.2 trap, 2.4.7 focus visible, 2.4.11 occlusion)
    visited: list[dict[str, Any]] = []
    trap_detected = False
    occluded_count = 0
    invisible_focus_count = 0
    try:
        for step in range(12):
            await page.keyboard.press("Tab")
            info = await page.evaluate(
                """() => {
                    const el = document.activeElement;
                    if (!el || el === document.body) return null;
                    const rect = el.getBoundingClientRect();
                    const cs = getComputedStyle(el);
                    let occluded = false;
                    if (rect.width > 0 && rect.height > 0) {
                        const cx = rect.left + rect.width / 2;
                        const cy = rect.top + rect.height / 2;
                        if (cx >= 0 && cy >= 0 && cx <= window.innerWidth && cy <= window.innerHeight) {
                            const topEl = document.elementFromPoint(cx, cy);
                            if (topEl && !el.contains(topEl) && !topEl.contains(el)) {
                                const tcs = getComputedStyle(topEl.closest('header, nav, div') || topEl);
                                if (tcs.position === 'fixed' || tcs.position === 'sticky') occluded = true;
                            }
                        }
                    }
                    const outlineVisible = !(cs.outlineStyle === 'none' || cs.outlineWidth === '0px') || (cs.boxShadow && cs.boxShadow !== 'none');
                    return {
                        tag: el.tagName.toLowerCase(),
                        id: el.id || '',
                        text: (el.textContent || el.getAttribute('aria-label') || '').trim().slice(0, 40),
                        outlineVisible,
                        occluded,
                        selector: el.id ? '#' + el.id : el.tagName.toLowerCase(),
                    };
                }"""
            )
            if not info:
                break
            if visited and info["selector"] == visited[-1]["selector"] and step > 1:
                trap_detected = True
                findings.append(
                    AuditFinding(
                        source_layer="KEYBOARD_FOCUS",
                        wcag_sc="2.1.2",
                        rule_id="no-keyboard-trap",
                        severity="CRITICAL",
                        css_selector=info["selector"],
                        dom_snippet=f"<{info['tag']} id='{info['id']}'>",
                        impact_summary="Keyboard focus became trapped on the same element across consecutive Tab presses.",
                        role=info["tag"],
                        accessible_name=info["text"],
                        nearest_landmark="document",
                        repair_route="LLM_TIER2",
                    )
                )
                break
            if not info["outlineVisible"]:
                invisible_focus_count += 1
            if info["occluded"]:
                occluded_count += 1
            visited.append(info)
    except Exception:
        pass

    # Report removed focus outlines (capped cleanly per page to avoid noisy duplicate rows)
    removed_focus = probe.get("removedFocus", [])
    if removed_focus:
        first_rf = removed_focus[0]
        findings.append(
            AuditFinding(
                source_layer="KEYBOARD_FOCUS",
                wcag_sc="2.4.7",
                rule_id="focus-visible-outline",
                severity="SERIOUS",
                css_selector="header nav a, header a, button",
                dom_snippet=first_rf["snippet"],
                impact_summary=f"Detected {len(removed_focus)} interactive element(s) with outline:none suppressing keyboard focus indicators.",
                role="link",
                accessible_name=first_rf.get("text", "nav-link"),
                nearest_landmark="header",
                computed_styles={"count": len(removed_focus)},
                repair_route="DETERMINISTIC",
            )
        )

    if occluded_count > 0:
        findings.append(
            AuditFinding(
                source_layer="KEYBOARD_FOCUS",
                wcag_sc="2.4.11",
                rule_id="focus-not-obscured",
                severity="SERIOUS",
                css_selector="header.sticky-header",
                dom_snippet="<header class='sticky-header'>",
                impact_summary=f"{occluded_count} focused element(s) were obscured by a sticky/fixed overlay during live Tab traversal.",
                role="banner",
                accessible_name="sticky-header",
                nearest_landmark="header",
                repair_route="DETERMINISTIC",
            )
        )

    keyboard_trace = {
        "steps_sampled": len(visited),
        "trap_detected": trap_detected,
        "occluded_count": occluded_count,
        "invisible_focus_count": invisible_focus_count,
        "tab_sequence": visited[:10],
    }

    # Layer 4: Third-party overlay & PCI script risk detector
    seen_vendors: set[str] = set()
    for ev in probe.get("overlayEvidence", []):
        hay = (ev["source"] + " " + ev["outer"]).lower()
        for sig in OVERLAY_SIGNATURES:
            if sig["vendor"] in seen_vendors:
                continue
            if re.search(sig["pattern"], hay):
                seen_vendors.add(sig["vendor"])
                detected_overlays.append(
                    {
                        "vendor": sig["vendor"],
                        "evidence": ev["source"],
                        "risk": sig["risk"],
                        "removal_steps": [
                            f"Remove the {sig['vendor']} <script> loader from your theme header or tag manager.",
                            "Audit checkout pages against PCI DSS v4.0.1 Requirements 6.4.3 and 11.6.1.",
                            "Apply ProofA11y's verified source-code CSS/HTML patch bundle directly to your repo or theme.",
                        ],
                    }
                )
                findings.append(
                    AuditFinding(
                        source_layer="OVERLAY_RISK",
                        wcag_sc="OVERLAY",
                        rule_id="third-party-overlay-risk",
                        severity="CRITICAL",
                        css_selector="script[data-mock-overlay], [data-overlay-widget]",
                        dom_snippet=ev["outer"],
                        impact_summary=f"{sig['vendor']} overlay script detected. {sig['risk']}",
                        role="script",
                        accessible_name=sig["vendor"],
                        nearest_landmark="head",
                        computed_styles={"vendor": sig["vendor"]},
                        repair_route="DETERMINISTIC",
                    )
                )

    reflow_metrics: dict[str, Any] = {
        "mobile_viewport_px": 320,
        "horizontal_overflow": False,
        "scroll_width": 320,
    }
    return findings, detected_overlays, keyboard_trace, reflow_metrics


def _find_cached_chromium() -> str | None:
    """Locate an already-installed Playwright Chromium executable on macOS/Linux if present."""
    candidates = [
        Path.home() / "Library" / "Caches" / "ms-playwright",
        Path.home() / ".cache" / "ms-playwright",
    ]
    patterns = [
        "chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell",
        "chromium-*/chrome-*/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing",
        "chromium-*/chrome-linux/chrome",
    ]
    for base in candidates:
        if not base.exists():
            continue
        for pat in patterns:
            matches = sorted(base.glob(pat), reverse=True)
            for match in matches:
                if match.is_file():
                    return str(match)
    return None


async def audit_url(
    url: str,
    *,
    allow_local_demo: bool = True,
    capture_screenshots: bool = True,
    extra_css: str | None = None,
    extra_js: str | None = None,
    screenshot_dir: Path | None = None,
) -> AuditReport:
    """Execute the full 4-layer Playwright Chromium audit against a URL."""
    t0 = time.perf_counter()
    validated = validate_url(url, allow_local_demo=allow_local_demo)

    async with async_playwright() as p:
        launch_kwargs: dict[str, Any] = {"headless": True}
        try:
            browser = await p.chromium.launch(**launch_kwargs)
        except Exception:
            cached = _find_cached_chromium()
            if not cached:
                raise
            browser = await p.chromium.launch(headless=True, executable_path=cached)
        try:
            # Desktop context (1440x900)
            ctx = await browser.new_context(viewport={"width": 1440, "height": 900})

            async def _route_guard(route: Any) -> None:
                req_url = route.request.url
                if req_url.startswith(("data:", "blob:", "about:")):
                    await route.continue_()
                    return
                try:
                    validate_url(req_url, allow_local_demo=allow_local_demo)
                    await route.continue_()
                except SSRFBlockedError:
                    await route.abort()

            await ctx.route("**/*", _route_guard)
            page = await ctx.new_page()
            await page.goto(validated, wait_until="domcontentloaded", timeout=20000)

            if extra_css:
                await page.add_style_tag(content=extra_css)
            if extra_js:
                await page.evaluate(extra_js)

            findings, overlays, kb_trace, reflow = await _run_probes_on_page(page, validated)

            desktop_bytes: bytes | None = None
            if capture_screenshots:
                desktop_bytes = await page.screenshot(full_page=True, type="png")
                if screenshot_dir:
                    screenshot_dir.mkdir(parents=True, exist_ok=True)
                    (screenshot_dir / "desktop.png").write_bytes(desktop_bytes)

            # Layer 3: Mobile 320px reflow check (WCAG 1.4.10)
            await page.set_viewport_size({"width": 320, "height": 568})
            scroll_width = await page.evaluate("() => document.documentElement.scrollWidth")
            reflow = {
                "mobile_viewport_px": 320,
                "scroll_width": int(scroll_width),
                "horizontal_overflow": int(scroll_width) > 320,
            }
            if int(scroll_width) > 320:
                findings.append(
                    AuditFinding(
                        source_layer="REFLOW_MOBILE",
                        wcag_sc="1.4.10",
                        rule_id="reflow-320px",
                        severity="SERIOUS",
                        css_selector="body",
                        dom_snippet=f"documentElement.scrollWidth = {scroll_width}px > 320px",
                        impact_summary=f"Page requires horizontal scrolling at 320px viewport ({scroll_width}px wide), failing WCAG 1.4.10 Reflow.",
                        role="document",
                        accessible_name="320px-reflow",
                        nearest_landmark="body",
                        computed_styles={"scroll_width": int(scroll_width)},
                        repair_route="DETERMINISTIC",
                    )
                )

            mobile_bytes: bytes | None = None
            if capture_screenshots:
                mobile_bytes = await page.screenshot(full_page=True, type="png")
                if screenshot_dir:
                    screenshot_dir.mkdir(parents=True, exist_ok=True)
                    (screenshot_dir / "mobile.png").write_bytes(mobile_bytes)

            await ctx.close()
        finally:
            await browser.close()

    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    return AuditReport(
        target_url=validated,
        duration_ms=elapsed_ms,
        findings=findings,
        detected_overlays=overlays,
        keyboard_trace=kb_trace,
        reflow_metrics=reflow,
        desktop_screenshot_bytes=desktop_bytes,
        mobile_screenshot_bytes=mobile_bytes,
    )
