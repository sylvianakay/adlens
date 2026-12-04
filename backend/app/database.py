"""The SQLite database: one table for campaigns, one for their daily numbers."""

import sqlite3
from pathlib import Path

from app.config import settings
from app.loading.google import load_google
from app.loading.meta import load_meta
from app.loading.models import MetricRow

SCHEMA = """
DROP TABLE IF EXISTS daily_metrics;
DROP TABLE IF EXISTS campaigns;

CREATE TABLE campaigns (
    platform      TEXT NOT NULL,
    campaign_id   TEXT NOT NULL,  -- text: Meta IDs are too long for JavaScript numbers
    name          TEXT NOT NULL,  -- the most recent name
    campaign_type TEXT NOT NULL,
    status        TEXT NOT NULL,  -- the most recent status
    PRIMARY KEY (platform, campaign_id)
);

CREATE TABLE daily_metrics (
    platform          TEXT NOT NULL,
    campaign_id       TEXT NOT NULL,
    date              TEXT NOT NULL,  -- "YYYY-MM-DD"
    spend             REAL NOT NULL,  -- EUR
    impressions       INTEGER NOT NULL,
    clicks            INTEGER NOT NULL,
    conversions       REAL,           -- NULL means not reported
    conversion_value  REAL,           -- EUR; NULL means not reported
    spend_original    REAL NOT NULL,
    currency_original TEXT NOT NULL,
    UNIQUE (platform, campaign_id, date),
    FOREIGN KEY (platform, campaign_id) REFERENCES campaigns (platform, campaign_id)
);

-- Every "Create Campaigns" attempt, created or failed. Never dropped: it is not rebuilt from the files.
CREATE TABLE IF NOT EXISTS created_campaigns (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    platform      TEXT NOT NULL,
    campaign_id   TEXT NOT NULL,  -- the mock ID
    name          TEXT NOT NULL,
    campaign_type TEXT NOT NULL,
    status        TEXT NOT NULL,  -- "created" or "failed"
    error         TEXT,
    request_body  TEXT NOT NULL,  -- the JSON we "sent"
    created_at    TEXT NOT NULL
);
"""


def connect(path: Path | str) -> sqlite3.Connection:
    """Open the database. Rows come back as dict-like objects: row["spend"]."""
    # FastAPI may open the connection in one thread and use it in another
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def get_connection():
    """Give each API request its own connection, and close it afterwards."""
    conn = connect(settings.database_file)
    try:
        yield conn
    finally:
        conn.close()


def save_rows(conn: sqlite3.Connection, rows: list[MetricRow]) -> None:
    """Create empty tables and fill them with the rows."""
    # Step 1: create the two empty tables
    conn.executescript(SCHEMA)

    # Step 2: find the most recent row of each campaign.
    # Rows are sorted from oldest to newest day, and each newer row replaces the older one,
    # so at the end we keep the last day's name and status (e.g. after a rename).
    latest: dict[tuple[str, str], MetricRow] = {}
    for row in sorted(rows, key=lambda row: row.date):
        latest[(row.platform, row.campaign_id)] = row

    # Step 3: save one row per campaign (20 rows).
    # Each "?" is filled with the next value, safely (no SQL injection).
    for row in latest.values():
        conn.execute(
            "INSERT INTO campaigns VALUES (?, ?, ?, ?, ?)",
            (row.platform, row.campaign_id, row.campaign_name, row.campaign_type, row.status),
        )

    # Campaigns made with "Create Campaigns" (created or failed) come back after every rebuild.
    # They have no daily rows yet, so the dashboard shows them with zero metrics.
    conn.execute(
        """
        INSERT INTO campaigns (platform, campaign_id, name, campaign_type, status)
        SELECT platform, campaign_id, name, campaign_type, status
        FROM created_campaigns
        """
    )

    # Step 4: save one row per campaign per day (280 rows)
    for row in rows:
        conn.execute(
            "INSERT INTO daily_metrics VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                row.platform,
                row.campaign_id,
                row.date,
                row.spend,
                row.impressions,
                row.clicks,
                row.conversions,  # None is saved as NULL
                row.conversion_value,
                row.spend_original,
                row.currency_original,
            ),
        )

    # Step 5: write everything to the database for good
    conn.commit()


def build_database(conn: sqlite3.Connection, data_dir: Path, eur_usd_rate: float) -> None:
    """Load both platform files and save them."""
    rows = load_google(data_dir / "google_ads_campaigns.json")
    rows += load_meta(data_dir / "meta_ads_insights.csv", eur_usd_rate)
    save_rows(conn, rows)
