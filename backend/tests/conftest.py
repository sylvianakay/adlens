"""Shared test helpers. pytest reads this file by itself; no import needed."""

import pytest

from app.config import settings
from app.database import build_database, connect

RATE = 1.0957


@pytest.fixture
def conn():
    """A fresh database in memory, filled from the real data files."""
    conn = connect(":memory:")
    build_database(conn, settings.data_path, RATE)
    yield conn
    conn.close()
