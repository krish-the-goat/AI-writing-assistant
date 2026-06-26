import pytest
from unittest.mock import AsyncMock, patch


# ─── Helper ───────────────────────────────────────────────────────────────────

async def create_and_login_user(client, db_session):
    """Register, verify, and login a user. Returns the login response."""
    from tests.test_auth import register_user, verify_user, login_user
    await register_user(client)
    await verify_user(client, db_session)
    return await login_user(client)


# ─── History Tests ───────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_history_empty(client, db_session):
    await create_and_login_user(client, db_session)
    resp = await client.get("/api/content/history")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_get_history_unauthenticated(client):
    resp = await client.get("/api/content/history")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_generate_content_unauthenticated(client):
    resp = await client.post("/api/content/generate", json={
        "prompt": "Write a blog post",
        "content_type": "blog_post",
        "tone": "Professional",
        "word_count": 300,
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_generate_content_invalid_type(client, db_session):
    await create_and_login_user(client, db_session)
    resp = await client.post("/api/content/generate", json={
        "prompt": "Write something",
        "content_type": "invalid_type",
        "tone": "Professional",
        "word_count": 300,
    })
    assert resp.status_code == 422  # Validation error — invalid content_type


@pytest.mark.asyncio
async def test_generate_content_invalid_word_count(client, db_session):
    await create_and_login_user(client, db_session)
    resp = await client.post("/api/content/generate", json={
        "prompt": "Write something",
        "content_type": "blog_post",
        "tone": "Professional",
        "word_count": 10,  # Below minimum of 50
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_generate_and_history(client, db_session):
    """Test that generating content creates a history entry."""
    await create_and_login_user(client, db_session)

    # Mock the AI service to return predictable chunks
    async def mock_stream(*args, **kwargs):
        yield "Hello "
        yield "World!"

    with patch("routers.content.generate_content_stream", side_effect=mock_stream):
        resp = await client.post("/api/content/generate", json={
            "prompt": "Test prompt",
            "content_type": "blog_post",
            "tone": "Professional",
            "word_count": 100,
        })
        assert resp.status_code == 200
        assert resp.text == "Hello World!"

    # Check history contains the entry
    resp = await client.get("/api/content/history")
    assert resp.status_code == 200
    history = resp.json()
    assert len(history) == 1
    assert history[0]["prompt"] == "Test prompt"
    assert history[0]["content_type"] == "blog_post"
    assert history[0]["generated_text"] == "Hello World!"


@pytest.mark.asyncio
async def test_delete_history(client, db_session):
    """Test deleting a history item."""
    await create_and_login_user(client, db_session)

    async def mock_stream(*args, **kwargs):
        yield "test content"

    with patch("routers.content.generate_content_stream", side_effect=mock_stream):
        await client.post("/api/content/generate", json={
            "prompt": "Delete me",
            "content_type": "email",
            "tone": "Casual",
            "word_count": 100,
        })

    # Get the ID
    resp = await client.get("/api/content/history")
    content_id = resp.json()[0]["id"]

    # Delete it
    resp = await client.delete(f"/api/content/history/{content_id}")
    assert resp.status_code == 200

    # Verify it's gone
    resp = await client.get("/api/content/history")
    assert len(resp.json()) == 0


@pytest.mark.asyncio
async def test_delete_nonexistent_history(client, db_session):
    await create_and_login_user(client, db_session)
    resp = await client.delete("/api/content/history/99999")
    assert resp.status_code == 404
