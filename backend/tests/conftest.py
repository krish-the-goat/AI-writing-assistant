import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from unittest.mock import patch

from database import Base, get_db
from main import app

# Use in-memory SQLite for tests
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=StaticPool, connect_args={"check_same_thread": False})
test_session_maker = async_sessionmaker(test_engine, expire_on_commit=False, class_=AsyncSession)


@pytest.fixture(scope="session")
def event_loop():
    """Create a single event loop for the entire test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    """Create all tables before each test, drop them after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def override_get_db():
    """Dependency override for the test database session."""
    async with test_session_maker() as session:
        yield session


# Override the DB dependency for all tests
app.dependency_overrides[get_db] = override_get_db

# Also patch the async_session_maker used by content router's _save_generated_text
import routers.content
routers.content.async_session_maker = test_session_maker


@pytest_asyncio.fixture
async def client():
    """Async HTTP test client with rate limiter disabled."""
    # Disable rate limiting for tests
    from utils.rate_limit import limiter
    limiter.enabled = False

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    limiter.enabled = True


@pytest_asyncio.fixture
async def db_session():
    """Direct DB session for test setup/assertions."""
    async with test_session_maker() as session:
        yield session
