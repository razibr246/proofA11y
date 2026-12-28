from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.core.config import get_settings
from apps.api.core.database import get_db
from apps.api.core.models import Organization, OrganizationMember, User
from apps.api.core.security import (
    AuthContext,
    create_access_token,
    hash_password,
    require_auth,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=120)
    organization_name: str = Field(default="", max_length=120)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:60] or "org"


def _set_auth_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key="proofa11y_access",
        value=token,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(select(User).where(User.email == payload.email.lower()))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")

    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        is_superadmin=False,
    )
    db.add(user)
    await db.flush()

    org_name = payload.organization_name.strip() or f"{user.full_name}'s Workspace"
    base_slug = _slugify(org_name)
    slug = f"{base_slug}-{user.id[:6]}"
    org = Organization(name=org_name, slug=slug, plan_tier="FREE", monthly_page_quota=25)
    db.add(org)
    await db.flush()

    membership = OrganizationMember(org_id=org.id, user_id=user.id, role="OWNER")
    db.add(membership)
    await db.commit()

    token = create_access_token(user.id, org.id, "OWNER", is_superadmin=user.is_superadmin)
    _set_auth_cookie(response, token)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "is_superadmin": user.is_superadmin,
        },
        "organization": {
            "id": org.id,
            "name": org.name,
            "slug": org.slug,
            "plan_tier": org.plan_tier,
            "role": "OWNER",
        },
    }


@router.post("/login")
async def login(
    payload: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(User).where(User.email == payload.email.lower()))
    user = res.scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    mem_res = await db.execute(
        select(OrganizationMember).where(OrganizationMember.user_id == user.id)
    )
    membership = mem_res.scalars().first()
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User has no organization membership")

    org = await db.get(Organization, membership.org_id)
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    token = create_access_token(user.id, org.id, membership.role, is_superadmin=user.is_superadmin)
    _set_auth_cookie(response, token)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "is_superadmin": user.is_superadmin,
        },
        "organization": {
            "id": org.id,
            "name": org.name,
            "slug": org.slug,
            "plan_tier": org.plan_tier,
            "role": membership.role,
        },
    }


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie("proofa11y_access", path="/")
    return {"ok": True}


@router.get("/me")
async def me(ctx: AuthContext = Depends(require_auth)):
    return {
        "user": {
            "id": ctx.user.id,
            "email": ctx.user.email,
            "full_name": ctx.user.full_name,
            "is_superadmin": ctx.user.is_superadmin,
        },
        "organization": {
            "id": ctx.org.id,
            "name": ctx.org.name,
            "slug": ctx.org.slug,
            "plan_tier": ctx.org.plan_tier,
            "monthly_page_quota": ctx.org.monthly_page_quota,
            "role": ctx.role,
        },
    }
