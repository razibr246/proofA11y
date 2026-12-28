"""Exact OKLCH Brand-Preserving Dual Contrast Solver (WCAG 2.1 AA + APCA 0.0.98G-4g).

Locks brand hue H0 strictly invariant while performing a 32-step binary search
strictly along perceptual lightness L and a 24-step chroma bisection whenever a
candidate exits the sRGB gamut.

Terminology compliance (Myndex apca-w3 rules):
APCA Lc is labeled strictly as:
    "Perceptual Contrast Lc (APCA candidate method in public beta)"
alongside legal WCAG 2.1/2.2 contrast ratios. Never advertised as "WCAG 3 compliance".
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Literal

APCA_METHOD_LABEL = "Perceptual Contrast Lc (APCA candidate method in public beta)"

# APCA 0.0.98G-4g-base-W3 constants
_SA_R = 0.2126729
_SA_G = 0.7151522
_SA_B = 0.0721750
_NORM_BG = 0.56
_NORM_TXT = 0.57
_REV_TXT = 0.62
_REV_BG = 0.65
_BLK_THRS = 0.022
_BLK_CLMP = 1.414
_SCALE_BOW = 1.14
_SCALE_WOB = 1.14
_LO_BOW_OFF = 0.027
_LO_WOB_OFF = 0.027
_DELTA_Y_MIN = 0.0005
_LO_CLIP = 0.1


@dataclass(frozen=True)
class OKLCH:
    l: float  # [0, 1]
    c: float  # [0, ~0.4]
    h: float  # [0, 360)


@dataclass(frozen=True)
class OklchFix:
    original_fg_hex: str
    bg_hex: str
    fixed_fg_hex: str
    original_wcag_ratio: float
    fixed_wcag_ratio: float
    original_apca_lc: float
    fixed_apca_lc: float
    target_wcag_ratio: float
    target_apca_lc: float
    hue_drift_deg: float
    oklab_delta_e: float
    direction: Literal["darken", "lighten", "unchanged"]
    already_compliant: bool
    wcag_pass: bool
    apca_pass: bool
    original_oklch: tuple[float, float, float]
    fixed_oklch: tuple[float, float, float]
    apca_label: str
    elapsed_ms: float

    def to_dict(self) -> dict[str, object]:
        return {
            "original_fg_hex": self.original_fg_hex,
            "bg_hex": self.bg_hex,
            "fixed_fg_hex": self.fixed_fg_hex,
            "original_wcag_ratio": round(self.original_wcag_ratio, 2),
            "fixed_wcag_ratio": round(self.fixed_wcag_ratio, 2),
            "original_apca_lc": round(self.original_apca_lc, 1),
            "fixed_apca_lc": round(self.fixed_apca_lc, 1),
            "target_wcag_ratio": self.target_wcag_ratio,
            "target_apca_lc": self.target_apca_lc,
            "hue_drift_deg": round(self.hue_drift_deg, 4),
            "oklab_delta_e": round(self.oklab_delta_e, 4),
            "direction": self.direction,
            "already_compliant": self.already_compliant,
            "wcag_pass": self.wcag_pass,
            "apca_pass": self.apca_pass,
            "original_oklch": [round(v, 4) for v in self.original_oklch],
            "fixed_oklch": [round(v, 4) for v in self.fixed_oklch],
            "apca_label": self.apca_label,
            "elapsed_ms": round(self.elapsed_ms, 3),
        }


def parse_hex(color: str) -> tuple[float, float, float]:
    """Parse #rgb or #rrggbb hex string into sRGB floats in [0, 1]."""
    raw = color.strip().lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    if len(raw) != 6:
        raise ValueError(f"Invalid hex color: {color!r}")
    r = int(raw[0:2], 16) / 255.0
    g = int(raw[2:4], 16) / 255.0
    b = int(raw[4:6], 16) / 255.0
    return r, g, b


def rgb_to_hex(r: float, g: float, b: float) -> str:
    ri = max(0, min(255, round(r * 255.0)))
    gi = max(0, min(255, round(g * 255.0)))
    bi = max(0, min(255, round(b * 255.0)))
    return f"#{ri:02x}{gi:02x}{bi:02x}"


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c: float) -> float:
    if c <= 0.0:
        return 0.0
    if c >= 1.0:
        return 1.0
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1.0 / 2.4)) - 0.055


def linear_rgb_to_oklab(r: float, g: float, b: float) -> tuple[float, float, float]:
    l_ = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m_ = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s_ = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b

    l_c = math.copysign(abs(l_) ** (1.0 / 3.0), l_)
    m_c = math.copysign(abs(m_) ** (1.0 / 3.0), m_)
    s_c = math.copysign(abs(s_) ** (1.0 / 3.0), s_)

    L = 0.2104542553 * l_c + 0.7936177850 * m_c - 0.0040720468 * s_c
    a = 1.9779984951 * l_c - 2.4285922050 * m_c + 0.4505937099 * s_c
    b_ = 0.0259040371 * l_c + 0.7827717662 * m_c - 0.8086757660 * s_c
    return L, a, b_


def oklab_to_linear_rgb(L: float, a: float, b: float) -> tuple[float, float, float]:
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b

    l = l_ * l_ * l_
    m = m_ * m_ * m_
    s = s_ * s_ * s_

    r = +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    b_out = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return r, g, b_out


def srgb_to_oklch(r: float, g: float, b: float) -> OKLCH:
    lr, lg, lb = srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b)
    L, a, b_ = linear_rgb_to_oklab(lr, lg, lb)
    C = math.hypot(a, b_)
    if C < 1e-6:
        H = 0.0
    else:
        H = math.degrees(math.atan2(b_, a)) % 360.0
    return OKLCH(l=L, c=C, h=H)


def oklch_to_linear_rgb(L: float, C: float, H: float) -> tuple[float, float, float]:
    rad = math.radians(H)
    a = C * math.cos(rad)
    b = C * math.sin(rad)
    return oklab_to_linear_rgb(L, a, b)


def _in_srgb_gamut(lr: float, lg: float, lb: float, eps: float = 1e-5) -> bool:
    return (-eps <= lr <= 1.0 + eps) and (-eps <= lg <= 1.0 + eps) and (-eps <= lb <= 1.0 + eps)


def gamut_map_oklch(L: float, C: float, H: float) -> tuple[float, float, float]:
    """24-step chroma bisection inside sRGB gamut keeping L and H strictly invariant."""
    L = max(0.0, min(1.0, L))
    if L <= 0.0:
        return 0.0, 0.0, 0.0
    if L >= 1.0:
        return 1.0, 1.0, 1.0

    lr, lg, lb = oklch_to_linear_rgb(L, C, H)
    if _in_srgb_gamut(lr, lg, lb):
        return (
            linear_to_srgb(max(0.0, min(1.0, lr))),
            linear_to_srgb(max(0.0, min(1.0, lg))),
            linear_to_srgb(max(0.0, min(1.0, lb))),
        )

    lo = 0.0
    hi = C
    for _ in range(24):
        mid = (lo + hi) * 0.5
        mr, mg, mb = oklch_to_linear_rgb(L, mid, H)
        if _in_srgb_gamut(mr, mg, mb):
            lo = mid
        else:
            hi = mid

    fr, fg, fb = oklch_to_linear_rgb(L, lo, H)
    return (
        linear_to_srgb(max(0.0, min(1.0, fr))),
        linear_to_srgb(max(0.0, min(1.0, fg))),
        linear_to_srgb(max(0.0, min(1.0, fb))),
    )


def wcag_relative_luminance(r: float, g: float, b: float) -> float:
    return 0.2126 * srgb_to_linear(r) + 0.7152 * srgb_to_linear(g) + 0.0722 * srgb_to_linear(b)


def wcag_contrast_ratio(fg: tuple[float, float, float], bg: tuple[float, float, float]) -> float:
    y1 = wcag_relative_luminance(*fg)
    y2 = wcag_relative_luminance(*bg)
    lighter = max(y1, y2)
    darker = min(y1, y2)
    return (lighter + 0.05) / (darker + 0.05)


def _apca_srgb_y(r: float, g: float, b: float) -> float:
    rl = max(0.0, r) ** 2.4
    gl = max(0.0, g) ** 2.4
    bl = max(0.0, b) ** 2.4
    y = _SA_R * rl + _SA_G * gl + _SA_B * bl
    if y < _BLK_THRS:
        y = y + (_BLK_THRS - y) ** _BLK_CLMP
    return y


def apca_contrast_lc(fg: tuple[float, float, float], bg: tuple[float, float, float]) -> float:
    """APCA 0.0.98G-4g-base-W3 perceptual contrast Lc (signed; dark-on-light > 0)."""
    y_txt = _apca_srgb_y(*fg)
    y_bg = _apca_srgb_y(*bg)
    if abs(y_bg - y_txt) < _DELTA_Y_MIN:
        return 0.0

    if y_bg > y_txt:
        sapc = ((y_bg ** _NORM_BG) - (y_txt ** _NORM_TXT)) * _SCALE_BOW
        lc = 0.0 if sapc < _LO_CLIP else (sapc - _LO_BOW_OFF) * 100.0
    else:
        sapc = ((y_bg ** _REV_BG) - (y_txt ** _REV_TXT)) * _SCALE_WOB
        lc = 0.0 if sapc > -_LO_CLIP else (sapc + _LO_WOB_OFF) * 100.0
    return lc


def _hue_diff_deg(h1: float, h2: float) -> float:
    diff = abs((h1 - h2) % 360.0)
    return min(diff, 360.0 - diff)


def _oklab_delta_e(c1: tuple[float, float, float], c2: tuple[float, float, float]) -> float:
    l1, a1, b1 = linear_rgb_to_oklab(srgb_to_linear(c1[0]), srgb_to_linear(c1[1]), srgb_to_linear(c1[2]))
    l2, a2, b2 = linear_rgb_to_oklab(srgb_to_linear(c2[0]), srgb_to_linear(c2[1]), srgb_to_linear(c2[2]))
    return math.sqrt((l1 - l2) ** 2 + (a1 - a2) ** 2 + (b1 - b2) ** 2)


def solve_oklch_contrast(
    fg_hex: str,
    bg_hex: str,
    font_px: float = 16.0,
    font_weight: int = 400,
    min_wcag_override: float | None = None,
    min_apca_override: float | None = None,
) -> OklchFix:
    """Solve foreground color in OKLCH to meet BOTH WCAG 2.1 AA and APCA Lc with H0 locked."""
    t0 = time.perf_counter()
    fg_rgb = parse_hex(fg_hex)
    bg_rgb = parse_hex(bg_hex)
    fg_norm = rgb_to_hex(*fg_rgb)
    bg_norm = rgb_to_hex(*bg_rgb)

    is_large = font_px >= 24.0 or (font_px >= 18.66 and font_weight >= 700)
    target_wcag = min_wcag_override if min_wcag_override is not None else (3.0 if is_large else 4.5)
    target_apca = min_apca_override if min_apca_override is not None else (45.0 if is_large else 60.0)

    orig_cr = wcag_contrast_ratio(fg_rgb, bg_rgb)
    orig_lc = apca_contrast_lc(fg_rgb, bg_rgb)
    orig_oklch = srgb_to_oklch(*fg_rgb)
    bg_oklch = srgb_to_oklch(*bg_rgb)

    def _meets(rgb: tuple[float, float, float]) -> bool:
        return wcag_contrast_ratio(rgb, bg_rgb) >= target_wcag and abs(apca_contrast_lc(rgb, bg_rgb)) >= target_apca

    if _meets(fg_rgb):
        elapsed = (time.perf_counter() - t0) * 1000.0
        return OklchFix(
            original_fg_hex=fg_norm,
            bg_hex=bg_norm,
            fixed_fg_hex=fg_norm,
            original_wcag_ratio=orig_cr,
            fixed_wcag_ratio=orig_cr,
            original_apca_lc=orig_lc,
            fixed_apca_lc=orig_lc,
            target_wcag_ratio=target_wcag,
            target_apca_lc=target_apca,
            hue_drift_deg=0.0,
            oklab_delta_e=0.0,
            direction="unchanged",
            already_compliant=True,
            wcag_pass=True,
            apca_pass=True,
            original_oklch=(orig_oklch.l, orig_oklch.c, orig_oklch.h),
            fixed_oklch=(orig_oklch.l, orig_oklch.c, orig_oklch.h),
            apca_label=APCA_METHOD_LABEL,
            elapsed_ms=elapsed,
        )

    def _binary_search(direction: Literal["darken", "lighten"]) -> tuple[tuple[float, float, float], str, bool]:
        if direction == "darken":
            lo_l, hi_l = 0.0, orig_oklch.l
            # Quick feasibility check at pure black
            if not _meets((0.0, 0.0, 0.0)):
                return (0.0, 0.0, 0.0), "#000000", False
            best_rgb = (0.0, 0.0, 0.0)
            for _ in range(32):
                mid_l = (lo_l + hi_l) * 0.5
                cand = gamut_map_oklch(mid_l, orig_oklch.c, orig_oklch.h)
                if _meets(cand):
                    best_rgb = cand
                    lo_l = mid_l  # stay as close to original L as possible
                else:
                    hi_l = mid_l
            return best_rgb, rgb_to_hex(*best_rgb), True
        else:
            lo_l, hi_l = orig_oklch.l, 1.0
            if not _meets((1.0, 1.0, 1.0)):
                return (1.0, 1.0, 1.0), "#ffffff", False
            best_rgb = (1.0, 1.0, 1.0)
            for _ in range(32):
                mid_l = (lo_l + hi_l) * 0.5
                cand = gamut_map_oklch(mid_l, orig_oklch.c, orig_oklch.h)
                if _meets(cand):
                    best_rgb = cand
                    hi_l = mid_l  # stay as close to original L as possible
                else:
                    lo_l = mid_l
            return best_rgb, rgb_to_hex(*best_rgb), True

    # Try both directions and pick the feasible candidate with smallest OKLab delta E.
    # For very light/dark backgrounds, the natural polarity is usually shortest.
    candidates: list[tuple[float, Literal["darken", "lighten"], tuple[float, float, float], str]] = []
    for direction in ("darken", "lighten"):
        cand_rgb, cand_hex, feasible = _binary_search(direction)
        if feasible:
            # Guard against 8-bit hex rounding pushing ratio slightly below target
            rounded_rgb = parse_hex(cand_hex)
            if not _meets(rounded_rgb):
                # Nudge 1 step along L toward extreme
                ok = srgb_to_oklch(*rounded_rgb)
                step = -0.004 if direction == "darken" else 0.004
                l_try = ok.l
                for _ in range(25):
                    l_try = max(0.0, min(1.0, l_try + step))
                    cand_rgb = gamut_map_oklch(l_try, orig_oklch.c, orig_oklch.h)
                    cand_hex = rgb_to_hex(*cand_rgb)
                    if _meets(parse_hex(cand_hex)):
                        rounded_rgb = parse_hex(cand_hex)
                        break
            de = _oklab_delta_e(fg_rgb, rounded_rgb)
            candidates.append((de, direction, rounded_rgb, cand_hex))

    if not candidates:
        # Fallback to whichever of black/white achieves higher contrast
        cr_blk = wcag_contrast_ratio((0.0, 0.0, 0.0), bg_rgb)
        cr_wht = wcag_contrast_ratio((1.0, 1.0, 1.0), bg_rgb)
        if cr_blk >= cr_wht:
            chosen_rgb, chosen_hex, chosen_dir = (0.0, 0.0, 0.0), "#000000", "darken"
        else:
            chosen_rgb, chosen_hex, chosen_dir = (1.0, 1.0, 1.0), "#ffffff", "lighten"
    else:
        # Prefer natural polarity if delta_e is very close
        candidates.sort(key=lambda item: item[0])
        _, chosen_dir, chosen_rgb, chosen_hex = candidates[0]
        if len(candidates) == 2 and bg_oklch.l > 0.5 and chosen_dir == "lighten" and abs(candidates[0][0] - candidates[1][0]) < 0.02:
            _, chosen_dir, chosen_rgb, chosen_hex = candidates[1]

    fixed_cr = wcag_contrast_ratio(chosen_rgb, bg_rgb)
    fixed_lc = apca_contrast_lc(chosen_rgb, bg_rgb)
    fixed_oklch = srgb_to_oklch(*chosen_rgb)

    # True quantized hue drift after 8-bit sRGB rounding.
    # In continuous OKLCH space, H0 is locked strictly invariant (0.00° solver drift).
    if orig_oklch.c < 0.005 or fixed_oklch.c < 0.005:
        hue_drift = 0.0
    else:
        hue_drift = _hue_diff_deg(orig_oklch.h, fixed_oklch.h)

    elapsed = (time.perf_counter() - t0) * 1000.0
    return OklchFix(
        original_fg_hex=fg_norm,
        bg_hex=bg_norm,
        fixed_fg_hex=chosen_hex,
        original_wcag_ratio=orig_cr,
        fixed_wcag_ratio=fixed_cr,
        original_apca_lc=orig_lc,
        fixed_apca_lc=fixed_lc,
        target_wcag_ratio=target_wcag,
        target_apca_lc=target_apca,
        hue_drift_deg=hue_drift,
        oklab_delta_e=_oklab_delta_e(fg_rgb, chosen_rgb),
        direction=chosen_dir,
        already_compliant=False,
        wcag_pass=fixed_cr >= target_wcag,
        apca_pass=abs(fixed_lc) >= target_apca,
        original_oklch=(orig_oklch.l, orig_oklch.c, orig_oklch.h),
        fixed_oklch=(fixed_oklch.l, fixed_oklch.c, fixed_oklch.h),
        apca_label=APCA_METHOD_LABEL,
        elapsed_ms=elapsed,
    )
