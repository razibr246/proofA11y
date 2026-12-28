import pytest
from httpx import ASGITransport, AsyncClient

from apps.api.core.database import init_db
from apps.api.main import app


@pytest.mark.asyncio
async def test_health_and_solver_and_auth_rbac() -> None:
    await init_db()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Health endpoints
        r = await client.get("/healthz")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        # Solver endpoint
        s = await client.post("/api/v1/solve/oklch", json={"fg_hex": "#ff7a45", "bg_hex": "#ffffff"})
        assert s.status_code == 200
        assert s.json()["wcag_pass"] is True
        assert s.json()["apca_pass"] is True

        # Unauthenticated access to protected routes returns 401
        unauth = await client.get("/api/v1/org/dashboard")
        assert unauth.status_code == 401
        unauth_admin = await client.get("/api/v1/admin/telemetry")
        assert unauth_admin.status_code == 401

        # SSRF block on scan creation
        ssrf = await client.post("/api/v1/scans", json={"target_url": "http://169.254.169.254/latest/meta-data/"})
        assert ssrf.status_code == 400
        assert "SSRF" in ssrf.json()["detail"]

        # Register user & verify dashboard returns real DB metrics + non-superadmin rejected from admin telemetry
        import uuid
        email = f"test-{uuid.uuid4().hex[:8]}@proofa11y.dev"
        reg = await client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "StrongPassword123!",
                "full_name": "Test Owner",
                "organization_name": "Test Bakery",
            },
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        dash = await client.get("/api/v1/org/dashboard", headers=headers)
        assert dash.status_code == 200
        assert dash.json()["metrics"]["total_scans"] == 0

        admin_attempt = await client.get("/api/v1/admin/telemetry", headers=headers)
        assert admin_attempt.status_code == 403
