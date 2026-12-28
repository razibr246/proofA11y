"""Idempotent seed for ready-to-use demo/sample accounts matching ProofA11y personas."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.core.models import Organization, OrganizationMember, User
from apps.api.core.security import hash_password

DEMO_ACCOUNTS = [
    {
        "email": "maya@crumbandhoney.demo",
        "password": "DemoPassword123!",
        "full_name": "Maya Rahman",
        "org_name": "Crumb & Honey Bakery",
        "org_slug": "demo-crumb-and-honey",
        "plan_tier": "STARTER",
        "monthly_page_quota": 25,
        "role": "OWNER",
    },
    {
        "email": "rafiq@shanticivic.demo",
        "password": "DemoPassword123!",
        "full_name": "Rafiq Hossain",
        "org_name": "Shanti Civic & Education Trust",
        "org_slug": "demo-shanti-civic",
        "plan_tier": "FREE",
        "monthly_page_quota": 25,
        "role": "EDITOR",
    },
    {
        "email": "tariq@pixelcraft.demo",
        "password": "DemoPassword123!",
        "full_name": "Tariq Ahmed",
        "org_name": "PixelCraft Web Agency",
        "org_slug": "demo-pixelcraft-agency",
        "plan_tier": "AGENCY",
        "monthly_page_quota": 750,
        "role": "ADMIN",
        "is_superadmin": False,
    },
    {
        "email": "elena@townportal.demo",
        "password": "DemoPassword123!",
        "full_name": "Elena Morales",
        "org_name": "Oakridge Town Portal",
        "org_slug": "demo-oakridge-town",
        "plan_tier": "GROWTH",
        "monthly_page_quota": 150,
        "role": "VIEWER",
        "is_superadmin": False,
    },
    {
        "email": "admin@proofa11y.demo",
        "password": "DemoPassword123!",
        "full_name": "Platform Superadmin",
        "org_name": "ProofA11y Labs HQ",
        "org_slug": "demo-proofa11y-hq",
        "plan_tier": "AGENCY",
        "monthly_page_quota": 750,
        "role": "OWNER",
        "is_superadmin": True,
    },
]


async def seed_demo_accounts(db: AsyncSession) -> None:
    """Create the 5 sample demo accounts covering every RBAC role if missing."""
    for acct in DEMO_ACCOUNTS:
        existing_user = (
            await db.execute(select(User).where(User.email == acct["email"]))
        ).scalar_one_or_none()
        if existing_user:
            continue

        user = User(
            email=acct["email"],
            password_hash=hash_password(acct["password"]),
            full_name=acct["full_name"],
            is_superadmin=bool(acct.get("is_superadmin", False)),
        )
        db.add(user)
        await db.flush()

        org = (
            await db.execute(select(Organization).where(Organization.slug == acct["org_slug"]))
        ).scalar_one_or_none()
        if not org:
            org = Organization(
                name=acct["org_name"],
                slug=acct["org_slug"],
                plan_tier=acct["plan_tier"],
                monthly_page_quota=acct["monthly_page_quota"],
            )
            db.add(org)
            await db.flush()

        db.add(
            OrganizationMember(
                org_id=org.id,
                user_id=user.id,
                role=acct["role"],
            )
        )
    await db.commit()
