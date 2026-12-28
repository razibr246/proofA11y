from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.core.database import get_db
from apps.api.core.models import ApprovalRequest, AuditLog
from apps.api.core.security import AuthContext, require_auth, require_role

router = APIRouter(prefix="/approvals", tags=["approvals"])


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["APPROVED", "REJECTED"]
    note: str = ""


@router.get("")
async def list_approvals(
    ctx: AuthContext = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(ApprovalRequest)
        .where(ApprovalRequest.org_id == ctx.org.id)
        .order_by(desc(ApprovalRequest.created_at))
        .limit(50)
    )
    items = res.scalars().all()
    return [
        {
            "id": a.id,
            "scan_id": a.scan_id,
            "action_type": a.action_type,
            "state": a.state,
            "payload": a.payload_json,
            "external_ref": a.external_ref,
            "decided_at": a.decided_at.isoformat() if a.decided_at else None,
            "created_at": a.created_at.isoformat(),
        }
        for a in items
    ]


@router.post("/{approval_id}/decision")
async def decide_approval(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    ctx: AuthContext = Depends(require_role("OWNER", "ADMIN", "EDITOR")),
    db: AsyncSession = Depends(get_db),
):
    if not idempotency_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Idempotency-Key header is required",
        )

    approval = await db.get(ApprovalRequest, approval_id)
    if not approval:
        raise HTTPException(status_code=404, detail="Approval request not found")
    if approval.org_id != ctx.org.id:
        raise HTTPException(status_code=403, detail="Cross-tenant access denied")

    if approval.state != "PENDING_APPROVAL":
        # Idempotent replay if already decided in the same state
        if approval.state in (payload.decision, "COMPLETED") and payload.decision == "APPROVED":
            return {
                "id": approval.id,
                "state": approval.state,
                "external_ref": approval.external_ref,
                "idempotent_replay": True,
            }
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Approval is already in state {approval.state}",
        )

    approval.decided_by = ctx.user.id
    approval.decided_at = datetime.now(UTC)

    if payload.decision == "APPROVED":
        approval.state = "APPROVED"
        # Hard-gated PR preview reference (never pushes to external client repos without explicit GitHub App config)
        approval.external_ref = f"pr-preview://proofa11y/scan/{approval.scan_id[:8]}"
        approval.state = "COMPLETED"
    else:
        approval.state = "REJECTED"

    db.add(
        AuditLog(
            org_id=ctx.org.id,
            actor_user_id=ctx.user.id,
            event_type=f"APPROVAL_{payload.decision}",
            resource_type="approval_request",
            resource_id=approval.id,
            metadata_json={"idempotency_key": idempotency_key, "note": payload.note},
        )
    )
    await db.commit()

    return {
        "id": approval.id,
        "scan_id": approval.scan_id,
        "state": approval.state,
        "external_ref": approval.external_ref,
        "decided_at": approval.decided_at.isoformat() if approval.decided_at else None,
        "idempotent_replay": False,
    }
