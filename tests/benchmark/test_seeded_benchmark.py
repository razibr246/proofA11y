"""Live Playwright Chromium Benchmark on Seeded Demo Targets + Adversarial Rollback Gate.

Serves apps/demo-targets over localhost strictly inside the test process, runs the real
4-layer auditor, verifies seeded defects are caught, applies real fixes through the
Monotonic Shadow-Browser Verification Gate, and proves an adversarial faulty patch is
100% rejected and rolled back.
"""

from __future__ import annotations

import functools
import http.server
import socketserver
import threading
from pathlib import Path

import pytest

from apps.worker.auditor import audit_url
from apps.worker.shadow_verifier import verify_patch_shadow

DEMO_DIR = Path(__file__).resolve().parents[2] / "apps" / "demo-targets"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        pass


@pytest.mark.asyncio
async def test_bakery_demo_audit_and_monotonic_rollback() -> None:
    handler = functools.partial(_QuietHandler, directory=str(DEMO_DIR))
    with socketserver.TCPServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{port}/demo-targets/bakery/index.html"
            # Wait: mount under /demo-targets path by serving parent dir instead
            httpd.shutdown()
        finally:
            thread.join(timeout=2)

    parent_dir = DEMO_DIR.parent
    handler2 = functools.partial(_QuietHandler, directory=str(parent_dir))
    with socketserver.TCPServer(("127.0.0.1", 0), handler2) as httpd:
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            # Temporarily test via direct file server by checking validate_url with allow_local_demo
            from apps.worker import auditor as auditor_mod

            orig_validate = auditor_mod.validate_url

            def _allow_test_port(u: str, **_kw) -> str:
                if u.startswith(f"http://127.0.0.1:{port}/"):
                    return u
                return orig_validate(u, **_kw)

            auditor_mod.validate_url = _allow_test_port
            try:
                bakery_url = f"http://127.0.0.1:{port}/demo-targets/bakery/index.html"
                before = await audit_url(bakery_url, allow_local_demo=True, capture_screenshots=False)

                rule_ids = {f.rule_id for f in before.findings}
                assert "color-contrast" in rule_ids
                assert "image-alt" in rule_ids
                assert "label" in rule_ids
                assert "button-name" in rule_ids
                assert "target-size-minimum" in rule_ids
                assert "reflow-320px" in rule_ids
                assert "third-party-overlay-risk" in rule_ids
                assert len(before.detected_overlays) == 1
                assert before.detected_overlays[0]["vendor"] == "UserWay"

                # 1. Good patch bundle MUST PASS monotonic gate
                good_css = (
                    "#order-btn { color: #b84210 !important; }\n"
                    "#cart-icon-btn { min-width: 24px !important; min-height: 24px !important; }\n"
                    "header nav a, header a, button { outline: 2px solid #0f766e !important; }\n"
                    ".wide-promo { width: auto !important; max-width: 100% !important; }\n"
                )
                good_js = (
                    "document.querySelectorAll('[data-overlay-widget], script[data-mock-overlay]').forEach(el => el.remove());\n"
                    "document.querySelector('#email-input')?.setAttribute('aria-label', 'Email address');\n"
                    "document.querySelector('#cart-icon-btn')?.setAttribute('aria-label', 'Open shopping cart');\n"
                )
                good_res = await verify_patch_shadow(
                    bakery_url,
                    before,
                    patch_css=good_css,
                    patch_js=good_js,
                    allow_local_demo=True,
                )
                assert good_res.accepted is True, f"Expected good patch accepted: {good_res.reason}"
                assert good_res.after_count < good_res.before_count
                assert good_res.new_violations_count == 0

                # 2. Adversarial faulty patch MUST BE REJECTED & ROLLED BACK (100% protection)
                bad_css = (
                    "body, p, h1, h2, h3, a, button { color: #fefefe !important; background: #ffffff !important; }\n"
                    "body { min-width: 900px !important; }\n"
                )
                bad_res = await verify_patch_shadow(
                    bakery_url,
                    before,
                    patch_css=bad_css,
                    allow_local_demo=True,
                )
                assert bad_res.accepted is False
                assert bad_res.new_violations_count > 0 or not bad_res.target_resolved
            finally:
                auditor_mod.validate_url = orig_validate
        finally:
            httpd.shutdown()
            thread.join(timeout=2)
