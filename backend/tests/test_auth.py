import pytest
from unittest.mock import patch, AsyncMock

# ─── Helper ───────────────────────────────────────────────────────────────────

async def register_user(client, email="test@example.com", password="securepassword123", full_name="Test User"):
    """Register a user and return the response."""
    return await client.post("/api/auth/register", json={
        "email": email,
        "password": password,
        "full_name": full_name,
    })


async def verify_user(client, db_session, email="test@example.com"):
    """Verify a user directly via DB (bypass email)."""
    from sqlalchemy.future import select
    from models.user import User

    result = await db_session.execute(select(User).where(User.email == email))
    user = result.scalar_one()
    code = user.verification_code or "000000"
    return await client.post("/api/auth/verify", json={"email": email, "code": code})


async def login_user(client, email="test@example.com", password="securepassword123"):
    """Login and return the response (cookie will be set on the client)."""
    return await client.post("/api/auth/login", data={
        "username": email,
        "password": password,
    }, headers={"Content-Type": "application/x-www-form-urlencoded"})


async def create_and_login_user(client, db_session, email="test@example.com"):
    """Full flow: register → verify → login. Returns the login response."""
    await register_user(client, email=email)
    await verify_user(client, db_session, email=email)
    return await login_user(client, email=email)


# ─── Registration Tests ──────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_register_success(client):
    resp = await register_user(client)
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == "test@example.com"
    assert data["full_name"] == "Test User"
    assert "id" in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client):
    await register_user(client)
    resp = await register_user(client)
    assert resp.status_code == 400
    assert "already registered" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_register_weak_password(client):
    resp = await register_user(client, password="short")
    assert resp.status_code == 422  # Pydantic validation error


# ─── Verification Tests ──────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_verify_email_success(client, db_session):
    await register_user(client)
    resp = await verify_user(client, db_session)
    assert resp.status_code == 200
    assert "verified" in resp.json()["message"].lower()


@pytest.mark.asyncio
async def test_verify_email_wrong_code(client):
    await register_user(client)
    resp = await client.post("/api/auth/verify", json={
        "email": "test@example.com",
        "code": "000000",
    })
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_verify_already_verified(client, db_session):
    await register_user(client)
    await verify_user(client, db_session)
    resp = await verify_user(client, db_session)
    assert resp.status_code == 200
    assert "already" in resp.json()["message"].lower()


# ─── Login Tests ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_login_success(client, db_session):
    await register_user(client)
    await verify_user(client, db_session)
    resp = await login_user(client)
    assert resp.status_code == 200
    assert "access_token" in resp.json()
    # Cookie should be set
    assert "access_token" in resp.cookies


@pytest.mark.asyncio
async def test_login_wrong_password(client, db_session):
    await register_user(client)
    await verify_user(client, db_session)
    resp = await login_user(client, password="wrongpassword123")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_unverified_user(client):
    await register_user(client)
    resp = await login_user(client)
    assert resp.status_code == 403
    assert "not verified" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_login_nonexistent_user(client):
    resp = await login_user(client, email="nobody@example.com")
    assert resp.status_code == 401


# ─── Protected Route Tests ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_me_authenticated(client, db_session):
    await create_and_login_user(client, db_session)
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 200
    assert resp.json()["email"] == "test@example.com"


@pytest.mark.asyncio
async def test_get_me_unauthenticated(client):
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401


# ─── Logout Tests ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_logout(client, db_session):
    await create_and_login_user(client, db_session)
    resp = await client.post("/api/auth/logout")
    assert resp.status_code == 200
    assert "logged out" in resp.json()["message"].lower()


# ─── Health Check ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_health_check(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


# ─── Forgot/Reset Password Tests ─────────────────────────────────────────────

@pytest.mark.asyncio
async def test_forgot_password(client, db_session):
    await register_user(client)
    
    with patch("routers.auth.send_password_reset_email") as mock_send_email:
        resp = await client.post("/api/auth/forgot-password", json={"email": "test@example.com"})
        assert resp.status_code == 200
        assert "reset code" in resp.json()["message"].lower()
        mock_send_email.assert_called_once()
        # Verify the user actually got a code assigned
        from sqlalchemy.future import select
        from models.user import User
        result = await db_session.execute(select(User).where(User.email == "test@example.com"))
        user = result.scalar_one()
        assert user.verification_code is not None

@pytest.mark.asyncio
async def test_reset_password(client, db_session):
    await register_user(client)
    
    # First request forgot password
    with patch("routers.auth.send_password_reset_email") as mock_send_email:
        await client.post("/api/auth/forgot-password", json={"email": "test@example.com"})
        
    # Get the code from DB
    from sqlalchemy.future import select
    from models.user import User
    result = await db_session.execute(select(User).where(User.email == "test@example.com"))
    user = result.scalar_one()
    code = user.verification_code
    
    # Now reset password
    resp = await client.post("/api/auth/reset-password", json={
        "email": "test@example.com",
        "code": code,
        "new_password": "newsecurepassword123"
    })
    
    assert resp.status_code == 200
    assert "successfully reset" in resp.json()["message"].lower()
    
    # Now try to log in with new password
    resp = await client.post("/api/auth/login", data={
        "username": "test@example.com",
        "password": "newsecurepassword123",
    }, headers={"Content-Type": "application/x-www-form-urlencoded"})
    
    # Wait, the user is unverified since we just registered them but didn't verify their email.
    # So login will return 403, but not 401. This means the password was correct!
    assert resp.status_code == 403 

@pytest.mark.asyncio
async def test_reset_password_invalid_code(client, db_session):
    await register_user(client)
    
    resp = await client.post("/api/auth/reset-password", json={
        "email": "test@example.com",
        "code": "wrong!",
        "new_password": "newsecurepassword123"
    })
    
    assert resp.status_code == 400
    assert "invalid" in resp.json()["detail"].lower()
