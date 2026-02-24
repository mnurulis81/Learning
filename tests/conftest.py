from __future__ import annotations

import asyncio
import os
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test.db"
os.environ["APP_ENV"] = "testing"
os.environ["DEBUG"] = "false"
os.environ["SECRET_KEY"] = "test-secret-key-for-testing-only-1234567890"
os.environ["REQUIRE_EMAIL_VERIFICATION"] = "false"
os.environ["REQUIRE_ADMIN_APPROVAL"] = "false"
os.environ["SMTP_ENABLED"] = "false"

from app.database import Base, get_db
from app.main import app
from app.models.user import User, UserRole
from app.utils.security import create_access_token, hash_password

TEST_DB_URL = "sqlite+aiosqlite:///./test.db"

engine = create_async_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
test_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
    async with test_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


app.dependency_overrides[get_db] = _override_get_db


@pytest_asyncio.fixture
async def db() -> AsyncGenerator[AsyncSession, None]:
    async with test_session_factory() as session:
        yield session


async def _create_user(db: AsyncSession, email: str, password: str, name: str, role: UserRole) -> User:
    user = User(
        email=email,
        hashed_password=hash_password(password),
        full_name=name,
        role=role,
        is_active=True,
        is_verified=True,
        is_approved=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@pytest_asyncio.fixture
async def admin_user(db: AsyncSession) -> User:
    return await _create_user(db, "testadmin@test.com", "Admin123!", "Test Admin", UserRole.ADMIN)


@pytest_asyncio.fixture
async def admin_token(admin_user: User) -> str:
    return create_access_token(admin_user.id, admin_user.role.value)


@pytest_asyncio.fixture
async def lp_user(db: AsyncSession) -> User:
    return await _create_user(db, "testlp@test.com", "LpPass123!", "Test LP", UserRole.LP)


@pytest_asyncio.fixture
async def lp_token(lp_user: User) -> str:
    return create_access_token(lp_user.id, lp_user.role.value)


@pytest_asyncio.fixture
async def syndicate_user(db: AsyncSession) -> User:
    return await _create_user(db, "testsyndicate@test.com", "SynPass123!", "Test Syndicate", UserRole.SYNDICATE)


@pytest_asyncio.fixture
async def syndicate_token(syndicate_user: User) -> str:
    return create_access_token(syndicate_user.id, syndicate_user.role.value)


@pytest_asyncio.fixture
async def founder_user(db: AsyncSession) -> User:
    return await _create_user(db, "testfounder@test.com", "FndPass123!", "Test Founder", UserRole.FOUNDER)


@pytest_asyncio.fixture
async def founder_token(founder_user: User) -> str:
    return create_access_token(founder_user.id, founder_user.role.value)


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
