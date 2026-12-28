from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.core.config import get_settings
from apps.api.core.database import get_db
from apps.api.core.models import (
    AgentRun,
    ApprovalRequest,
    Organization,
    Patch,
    Scan,
    Violation,
)
from apps.api.core.security import AuthContext, require_auth, require_superadmin

router = APIRouter(tags=["dashboard"])


@router.get("/org/dashboard")
async def org_dashboard(
    ctx: AuthContext = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    scans_count = (
        await db.execute(select(func.count(Scan.id)).where(Scan.org_id == ctx.org.id))
    ).scalar_one()
    completed_scans = (
        await db.execute(
            select(func.count(Scan.id)).where(Scan.org_id == ctx.org.id, Scan.status == "COMPLETED")
        )
    ).scalar_one()
    total_violations = (
        await db.execute(select(func.count(Violation.id)).where(Violation.org_id == ctx.org.id))
    ).scalar_one()
    verified_patches = (
        await db.execute(
            select(func.count(Patch.id)).where(
                Patch.org_id == ctx.org.id, Patch.verification_status == "VERIFIED_PASS"
            )
        )
    ).scalar_one()
    pending_approvals = (
        await db.execute(
            select(func.count(ApprovalRequest.id)).where(
                ApprovalRequest.org_id == ctx.org.id, ApprovalRequest.state == "PENDING_APPROVAL"
            )
        )
    ).scalar_one()
    llm_cost = (
        await db.execute(
            select(func.coalesce(func.sum(AgentRun.estimated_cost_usd), 0.0)).where(
                AgentRun.org_id == ctx.org.id
            )
        )
    ).scalar_one()

    return {
        "organization": {
            "id": ctx.org.id,
            "name": ctx.org.name,
            "plan_tier": ctx.org.plan_tier,
            "monthly_page_quota": ctx.org.monthly_page_quota,
            "role": ctx.role,
        },
        "metrics": {
            "total_scans": int(scans_count),
            "completed_scans": int(completed_scans),
            "total_violations_detected": int(total_violations),
            "verified_patches": int(verified_patches),
            "pending_approvals": int(pending_approvals),
            "total_llm_cost_usd": round(float(llm_cost), 6),
        },
    }


@router.get("/admin/telemetry")
async def admin_telemetry(
    _ctx: AuthContext = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    org_count = (await db.execute(select(func.count(Organization.id)))).scalar_one()
    scan_count = (await db.execute(select(func.count(Scan.id)))).scalar_one()
    tokens_in = (
        await db.execute(select(func.coalesce(func.sum(AgentRun.total_input_tokens), 0)))
    ).scalar_one()
    tokens_out = (
        await db.execute(select(func.coalesce(func.sum(AgentRun.total_output_tokens), 0)))
    ).scalar_one()
    total_cost = (
        await db.execute(select(func.coalesce(func.sum(AgentRun.estimated_cost_usd), 0.0)))
    ).scalar_one()
    return {
        "organizations": int(org_count),
        "total_scans": int(scan_count),
        "total_input_tokens": int(tokens_in),
        "total_output_tokens": int(tokens_out),
        "total_estimated_cost_usd": round(float(total_cost), 6),
        "emergency_kill_switch": settings.emergency_kill_switch,
        "max_scan_llm_budget_usd": settings.max_scan_llm_budget_usd,
    }
