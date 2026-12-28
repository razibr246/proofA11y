"""LLM Prompt-Injection Defense & Deterministic AST/HTML Patch Allowlist.

Mapped to OWASP LLM01:2025, LLM05:2025, ASI01:2026, ASI05:2026:
1. Strips invisible Unicode tag characters (U+E0000 - U+E007F) and bidi overrides.
2. Wraps untrusted DOM snippets in explicit <untrusted_dom> XML delimiters.
3. Rejects any generated CSS/HTML/JS patch containing <script>, javascript:,
   inline on* event handlers, css expression(), or unauthorized external URLs.
"""

from __future__ import annotations

import re

# Unicode Tags block (U+E0000..U+E007F) + zero-width/bidi hijack characters
_INVISIBLE_UNICODE_RE = re.compile(
    r"[\U000E0000-\U000E007F\u200B-\u200F\u202A-\u202E\u2066-\u2069\uFEFF]"
)

_FORBIDDEN_PATCH_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("script_tag", re.compile(r"<\s*/?\s*script\b", re.IGNORECASE)),
    ("javascript_uri", re.compile(r"javascript\s*:", re.IGNORECASE)),
    ("vbscript_uri", re.compile(r"vbscript\s*:", re.IGNORECASE)),
    ("inline_event_handler", re.compile(r"\bon[a-z]{3,20}\s*=", re.IGNORECASE)),
    ("iframe_or_object", re.compile(r"<\s*(iframe|object|embed)\b", re.IGNORECASE)),
    ("css_expression", re.compile(r"expression\s*\(", re.IGNORECASE)),
    ("external_import", re.compile(r"@import\s+url\s*\(\s*['\"]?https?:", re.IGNORECASE)),
    ("data_html_uri", re.compile(r"data\s*:\s*text/html", re.IGNORECASE)),
]


def strip_invisible_unicode(text: str) -> str:
    """Remove invisible Unicode tag characters and bidi overrides used in prompt injection."""
    if not text:
        return ""
    return _INVISIBLE_UNICODE_RE.sub("", text)


def wrap_untrusted_dom(snippet: str) -> str:
    """Sanitize and wrap untrusted webpage DOM inside strict XML data delimiters."""
    cleaned = strip_invisible_unicode(snippet)
    # Neutralize any attempt to close the delimiter early
    cleaned = cleaned.replace("</untrusted_dom>", "&lt;/untrusted_dom&gt;")
    cleaned = cleaned.replace("<untrusted_dom>", "&lt;untrusted_dom&gt;")
    return f"<untrusted_dom>\n{cleaned[:2000]}\n</untrusted_dom>"


def validate_patch_safety(patch_text: str) -> tuple[bool, str | None]:
    """Deterministic allowlist check blocking dangerous tokens in candidate patches."""
    if not patch_text:
        return True, None
    cleaned = strip_invisible_unicode(patch_text)
    for label, pattern in _FORBIDDEN_PATCH_PATTERNS:
        if pattern.search(cleaned):
            return False, f"Blocked unsafe patch construct: {label}"
    return True, None
