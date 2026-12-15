import os

# Settings() is created when app.core.config is imported, and SECRET_KEY and
# POSTGRES_PASSWORD are required. Set test values before any test module imports
# the app (no effect if already set). Tests use SQLite or mock the database.
os.environ.setdefault("SECRET_KEY", "test-secret-key-" + "x" * 48)
os.environ.setdefault("POSTGRES_PASSWORD", "test")

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app


@pytest.fixture
def db() -> Iterator[Session]:
    """A fresh, empty in-memory SQLite database for each test."""
    # StaticPool keeps a single connection, so every session (including the ones
    # FastAPI opens in its worker threads) sees the same in-memory database.
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    """A test client whose routes use the test database."""

    def _get_db() -> Iterator[Session]:
        yield db

    app.dependency_overrides[get_db] = _get_db
    try:
        # HTTPS, so the client sends back the Secure auth cookie like a browser does.
        yield TestClient(app, base_url="https://testserver")
    finally:
        app.dependency_overrides.clear()
