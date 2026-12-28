from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.core.config import get_settings
from apps.api.core.database import AsyncSessionLocal, get_db
from apps.api.core.evidence import GUIDED_MANUAL_CHECKLIST
from apps.api.core.models import (
    ApprovalRequest,
    EvidenceBundle,
    Organization,
    Patch,
    Scan,
    Site,
    VerificationRun,
    Violation,
)
from apps.api.core.repair_pipeline import schedule_scan_task
from apps.api.core.security import AuthContext, get_optional_auth
from apps.worker.auditor import audit_url
from apps.worker.shadow_verifier import verify_patch_shadow
from apps.worker.ssrf_guard import SSRFBlockedError, validate_url

router = APIRouter(prefix="/scans", tags=["scans"])

DEMO_ORG_SLUG = "proofa11y-public-demo"


class CreateScanRequest(BaseModel):
    target_url: str = Field(min_length=4, max_length=2048)
    wcag_target: str = Field(default="WCAG22AA")


async def _get_or_create_demo_org(db: AsyncSession) -> Organization:
    res = await db.execute(select(Organization).where(Organization.slug == DEMO_ORG_SLUG))
    org = res.scalar_one_or_none()
    if org:
        return org
    org = Organization(
        name="ProofA11y Public Demo Workspace",
        slug=DEMO_ORG_SLUG,
        plan_tier="FREE",
        monthly_page_quota=100,
    )
    db.add(org)
    await db.flush()
    return org


def _is_demo_target(url: str) -> bool:
    return "/demo-targets/" in url


async def _serialize_scan(db: AsyncSession, scan: Scan, include_details: bool = True) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": scan.id,
        "org_id": scan.org_id,
        "target_url": scan.target_url,
        "wcag_target": scan.wcag_target,
        "status": scan.status,
        "is_demo_target": scan.is_demo_target,
        "detected_overlays": scan.detected_overlays or [],
        "before_violation_count": scan.before_violation_count,
        "after_violation_count": scan.after_violation_count,
        "before_screenshot_url": f"/api/v1/scans/{scan.id}/screenshots/before-desktop" if scan.before_screenshot_key else None,
        "after_screenshot_url": f"/api/v1/scans/{scan.id}/screenshots/after-desktop" if scan.after_screenshot_key else None,
        "before_mobile_screenshot_url": f"/api/v1/scans/{scan.id}/screenshots/before-mobile" if scan.before_mobile_screenshot_key else None,
        "after_mobile_screenshot_url": f"/api/v1/scans/{scan.id}/screenshots/after-mobile" if scan.after_mobile_screenshot_key else None,
        "keyboard_trace": scan.keyboard_trace_json or {},
        "reflow_metrics": scan.reflow_metrics_json or {},
        "events": scan.agent_events_json or [],
        "error_message": scan.error_message,
        "duration_ms": scan.duration_ms,
        "created_at": scan.created_at.isoformat(),
        "completed_at": scan.completed_at.isoformat() if scan.completed_at else None,
        "automated_coverage_note": get_settings().automated_coverage_note,
    }
    if not include_details:
        return data

    v_res = await db.execute(select(Violation).where(Violation.scan_id == scan.id))
    violations = v_res.scalars().all()
    v_items = []
    for v in violations:
        p_res = await db.execute(select(Patch).where(Patch.violation_id == v.id))
        patches = p_res.scalars().all()
        p_items = []
        for p in patches:
            vr_res = await db.execute(select(VerificationRun).where(VerificationRun.patch_id == p.id))
            vruns = vr_res.scalars().all()
            p_items.append(
                {
                    "id": p.id,
                    "patch_format": p.patch_format,
                    "unified_diff": p.unified_diff,
                    "css_snippet": p.css_snippet,
                    "liquid_snippet": p.liquid_snippet,
                    "wordpress_snippet": p.wordpress_snippet,
                    "rationale": p.rationale,
                    "oklch_metadata": p.oklch_metadata,
                    "confidence": p.confidence,
                    "verification_status": p.verification_status,
                    "verification_runs": [
                        {
                            "attempt_no": vr.attempt_no,
                            "target_resolved": vr.target_resolved,
                            "new_violations_count": vr.new_violations_count,
                            "cls_delta": vr.cls_delta,
                            "accepted": vr.accepted,
                            "telemetry": vr.telemetry_json,
                        }
                        for vr in vruns
                    ],
                }
            )
        v_items.append(
            {
                "id": v.id,
                "source_layer": v.source_layer,
                "wcag_sc": v.wcag_sc,
                "rule_id": v.rule_id,
                "severity": v.severity,
                "semantic_fingerprint": v.semantic_fingerprint,
                "css_selector": v.css_selector,
                "dom_snippet": v.dom_snippet,
                "impact_summary": v.impact_summary,
                "computed_styles": v.computed_styles,
                "repair_route": v.repair_route,
                "status": v.status,
                "patches": p_items,
            }
        )

    ev_res = await db.execute(select(EvidenceBundle).where(EvidenceBundle.scan_id == scan.id))
    ev = ev_res.scalar_one_or_none()
    ap_res = await db.execute(select(ApprovalRequest).where(ApprovalRequest.scan_id == scan.id))
    ap = ap_res.scalars().first()

    data["violations"] = v_items
    data["guided_manual_checklist"] = GUIDED_MANUAL_CHECKLIST
    data["evidence"] = (
        {
            "bundle_sha256": ev.bundle_sha256,
            "pdf_url": f"/api/v1/scans/{scan.id}/evidence/pdf",
            "earl_url": f"/api/v1/scans/{scan.id}/evidence/earl",
            "automated_coverage_note": ev.automated_coverage_note,
            "created_at": ev.created_at.isoformat(),
        }
        if ev
        else None
    )
    data["approval"] = (
        {
            "id": ap.id,
            "state": ap.state,
            "action_type": ap.action_type,
            "external_ref": ap.external_ref,
            "decided_at": ap.decided_at.isoformat() if ap.decided_at else None,
        }
        if ap
        else None
    )
    return data


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def create_scan(
    payload: CreateScanRequest,
    ctx: AuthContext | None = Depends(get_optional_auth),
    db: AsyncSession = Depends(get_db),
):
    raw_url = payload.target_url.strip()
    is_demo = _is_demo_target(raw_url)
    try:
        validated_url = validate_url(raw_url, allow_local_demo=True, resolve_dns=not is_demo)
    except SSRFBlockedError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"SSRF Guard blocked URL: {exc}") from exc

    org = ctx.org if ctx else await _get_or_create_demo_org(db)
    parsed = urlparse(validated_url)
    base_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path if is_demo else ''}"

    site_res = await db.execute(
        select(Site).where(Site.org_id == org.id, Site.base_url == base_url)
    )
    site = site_res.scalar_one_or_none()
    if not site:
        site = Site(org_id=org.id, base_url=base_url, cms_stack="UNKNOWN")
        db.add(site)
        await db.flush()

    scan = Scan(
        org_id=org.id,
        site_id=site.id,
        target_url=validated_url,
        wcag_target=payload.wcag_target,
        status="QUEUED",
        is_demo_target=is_demo,
    )
    db.add(scan)
    await db.commit()

    schedule_scan_task(scan.id)
    return {"id": scan.id, "status": scan.status, "target_url": scan.target_url, "is_demo_target": scan.is_demo_target}


@router.get("")
async def list_scans(
    ctx: AuthContext | None = Depends(get_optional_auth),
    db: AsyncSession = Depends(get_db),
):
    if ctx:
        res = await db.execute(
            select(Scan).where(Scan.org_id == ctx.org.id).order_by(desc(Scan.created_at)).limit(30)
        )
    else:
        demo_org = await _get_or_create_demo_org(db)
        res = await db.execute(
            select(Scan).where(Scan.org_id == demo_org.id).order_by(desc(Scan.created_at)).limit(20)
        )
    scans = res.scalars().all()
    return [await _serialize_scan(db, s, include_details=False) for s in scans]


@router.get("/{scan_id}")
async def get_scan(
    scan_id: str,
    db: AsyncSession = Depends(get_db),
):
    scan = await db.get(Scan, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    return await _serialize_scan(db, scan, include_details=True)


@router.get("/{scan_id}/stream")
async def stream_scan_events(scan_id: str):
    """Server-Sent Events streaming real stage progress and shadow-gate summaries."""
    async def event_gen():
        last_seq = 0
        for _ in range(90):
            async with AsyncSessionLocal() as session:
                scan = await session.get(Scan, scan_id)
                if not scan:
                    yield f"event: error\ndata: {json.dumps({'error': 'Scan not found'})}\n\n"
                    return
                events = scan.agent_events_json or []
                for ev in events:
                    seq = int(ev.get("seq", 0))
                    if seq > last_seq:
                        last_seq = seq
                        yield f"id: {seq}\nevent: stage\ndata: {json.dumps(ev)}\n\n"
                if scan.status in ("COMPLETED", "FAILED", "CANCELLED"):
                    yield f"event: done\ndata: {json.dumps({'status': scan.status, 'scan_id': scan.id})}\n\n"
                    return
            await asyncio.sleep(0.5)

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@router.post("/{scan_id}/cancel")
async def cancel_scan(scan_id: str, db: AsyncSession = Depends(get_db)):
    scan = await db.get(Scan, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    if scan.status in ("QUEUED", "AUDITING", "REPAIRING", "VERIFYING"):
        scan.status = "CANCELLED"
        await db.commit()
    return {"id": scan.id, "status": scan.status}


@router.post("/{scan_id}/test-rollback")
async def test_adversarial_rollback(scan_id: str, db: AsyncSession = Depends(get_db)):
    """Judge-clickable live demonstration: inject a deliberately broken patch into Chromium
    and prove the Monotonic Shadow-Browser Verification Gate rejects & rolls it back."""
    scan = await db.get(Scan, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    before = await audit_url(scan.target_url, allow_local_demo=True, capture_screenshots=False)
    # Faulty candidate patch intentionally degrades contrast and adds horizontal overflow
    faulty_css = (
        "body, p, h1, h2, h3, a, button { color: #fefefe !important; background: #ffffff !important; }\n"
        "body { min-width: 900px !important; }\n"
        "header nav a { outline: none !important; }\n"
    )
    res = await verify_patch_shadow(
        scan.target_url,
        before,
        patch_css=faulty_css,
        allow_local_demo=True,
        capture_screenshots=False,
    )
    return {
        "scan_id": scan.id,
        "demo_label": "Adversarial Faulty Patch Rollback Verification (Live Chromium)",
        "faulty_patch_css": faulty_css.strip(),
        "verification": res.to_dict(),
    }


@router.get("/{scan_id}/screenshots/{kind}")
async def get_screenshot(scan_id: str, kind: str, db: AsyncSession = Depends(get_db)):
    scan = await db.get(Scan, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    mapping = {
        "before-desktop": scan.before_screenshot_key,
        "after-desktop": scan.after_screenshot_key,
        "before-mobile": scan.before_mobile_screenshot_key,
        "after-mobile": scan.after_mobile_screenshot_key,
    }
    key = mapping.get(kind)
    if not key or not Path(key).exists():
        raise HTTPException(status_code=404, detail="Screenshot not available")
    return FileResponse(key, media_type="image/png")


@router.get("/{scan_id}/evidence")
async def get_evidence_meta(scan_id: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(EvidenceBundle).where(EvidenceBundle.scan_id == scan_id))
    ev = res.scalar_one_or_none()
    if not ev:
        raise HTTPException(status_code=404, detail="Evidence bundle not ready")
    return {
        "scan_id": ev.scan_id,
        "bundle_sha256": ev.bundle_sha256,
        "automated_coverage_note": ev.automated_coverage_note,
        "pdf_url": f"/api/v1/scans/{scan_id}/evidence/pdf",
        "earl_url": f"/api/v1/scans/{scan_id}/evidence/earl",
        "created_at": ev.created_at.isoformat(),
    }


@router.get("/{scan_id}/evidence/pdf")
async def download_evidence_pdf(scan_id: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(EvidenceBundle).where(EvidenceBundle.scan_id == scan_id))
    ev = res.scalar_one_or_none()
    if not ev or not Path(ev.pdf_object_key).exists():
        raise HTTPException(status_code=404, detail="Evidence PDF not found")
    return FileResponse(
        ev.pdf_object_key,
        media_type="application/pdf",
        filename=f"proofa11y-evidence-{scan_id[:8]}.pdf",
    )


@router.get("/{scan_id}/evidence/earl")
async def download_evidence_earl(scan_id: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(EvidenceBundle).where(EvidenceBundle.scan_id == scan_id))
    ev = res.scalar_one_or_none()
    if not ev or not Path(ev.earl_jsonld_key).exists():
        raise HTTPException(status_code=404, detail="Evidence EARL JSON-LD not found")
    return FileResponse(
        ev.earl_jsonld_key,
        media_type="application/ld+json",
        filename=f"proofa11y-earl-{scan_id[:8]}.jsonld",
    )
