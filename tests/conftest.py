"""Shared pytest fixtures.

The Art Institute API is stubbed so tests are deterministic and offline.
Each test gets a fresh in-memory SQLite database.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.routers.places as places_router
import app.routers.projects as projects_router
from app.database import Base, get_db
from app.main import app
from app.services.artic_api import ArticUnavailableError

# external_id convention used across tests:
#   < 1_000_000          -> valid artwork
#   == 999_999_999       -> confirmed 404 (does not exist)
#   == 777               -> upstream API unavailable
VALID_CEILING = 1_000_000
NOT_FOUND_ID = 999_999_999
UNAVAILABLE_ID = 777


async def fake_fetch_artwork_title(external_id: int):
    if external_id == UNAVAILABLE_ID:
        raise ArticUnavailableError("Art Institute API is unavailable")
    if external_id >= VALID_CEILING:
        return None
    return f"Artwork {external_id}"


@pytest.fixture
def client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(places_router, "fetch_artwork_title", fake_fetch_artwork_title)
    monkeypatch.setattr(projects_router, "fetch_artwork_title", fake_fetch_artwork_title)

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
