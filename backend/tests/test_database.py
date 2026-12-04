import sqlite3

import pytest

from app.config import settings
from app.database import build_database, connect, save_rows
from app.loading.models import MetricRow

RATE = 1.0957


@pytest.fixture
def conn():
    """A fresh database in memory, filled from the real data files."""
    conn = connect(":memory:")
    build_database(conn, settings.data_path, RATE)
    yield conn
    conn.close()


def test_row_counts(conn):
    assert conn.execute("SELECT COUNT(*) FROM daily_metrics").fetchone()[0] == 280
    assert conn.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0] == 20


def test_campaign_keeps_its_latest_name(conn):
    # Renamed on 2026-11-25: "PMax | Running Shoes" -> "PMax | Running Shoes | GR"
    row = conn.execute("SELECT name FROM campaigns WHERE campaign_id = '21458730011'").fetchone()
    assert row["name"] == "PMax | Running Shoes | GR"


def test_campaign_keeps_its_latest_status(conn):
    # Search | Gym Equipment was paused from 2026-11-25
    row = conn.execute("SELECT status FROM campaigns WHERE campaign_id = '21458730024'").fetchone()
    assert row["status"] == "paused"


def test_meta_id_is_stored_as_exact_text(conn):
    row = conn.execute(
        "SELECT campaign_id FROM campaigns WHERE name = 'Sales | Running Shoes | Advantage+'"
    ).fetchone()
    assert row["campaign_id"] == "120214857360010471"


def test_not_reported_is_null(conn):
    # Leads campaigns have no money value
    row = conn.execute(
        """
        SELECT COUNT(*) FROM daily_metrics d
        JOIN campaigns c ON c.platform = d.platform AND c.campaign_id = d.campaign_id
        WHERE c.campaign_type = 'leads' AND d.conversion_value IS NOT NULL
        """
    ).fetchone()
    assert row[0] == 0


def test_seven_day_spend_for_all_platforms(conn):
    row = conn.execute(
        "SELECT SUM(spend) FROM daily_metrics WHERE date BETWEEN '2026-11-23' AND '2026-11-29'"
    ).fetchone()
    assert row[0] == pytest.approx(10178.83, abs=0.01)


def test_same_campaign_and_day_cannot_be_saved_twice():
    row = MetricRow(
        platform="google",
        campaign_id="1",
        campaign_name="Test",
        campaign_type="search",
        status="active",
        date="2026-11-25",
        spend=1.0,
        impressions=10,
        clicks=1,
        conversions=0.0,
        conversion_value=0.0,
        spend_original=1.0,
        currency_original="EUR",
    )
    conn = connect(":memory:")

    with pytest.raises(sqlite3.IntegrityError):
        save_rows(conn, [row, row])
