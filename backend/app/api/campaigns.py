"""GET /campaigns: one row per campaign for a date range, plus a totals row."""

import sqlite3
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Depends

from app.database import get_connection
from app.loading.models import calculate_ctr

router = APIRouter()

DEFAULT_DAYS = 7

# One row per campaign. The date range sits in the JOIN (not in WHERE), so a campaign
# with no days in the range still appears, with 0 spend (LEFT JOIN keeps it).
CAMPAIGNS_SQL = """
SELECT
    c.platform,
    c.campaign_id,
    c.name AS campaign_name,  -- field names of the brief's unified schema
    c.campaign_type,
    c.status,
    'EUR' AS currency,         -- every amount is converted to EUR when loading
    COALESCE(SUM(d.spend), 0)       AS spend,
    COALESCE(SUM(d.impressions), 0) AS impressions,
    COALESCE(SUM(d.clicks), 0)      AS clicks,
    SUM(d.conversions)              AS conversions,
    SUM(d.conversion_value)         AS conversion_value
FROM campaigns c
LEFT JOIN daily_metrics d
    ON d.platform = c.platform
    AND d.campaign_id = c.campaign_id
    AND d.date BETWEEN ? AND ?
"""


def default_date_range(conn: sqlite3.Connection) -> tuple[str, str]:
    """The last 7 days of data, counted back from the newest date in the data (not from today)."""
    newest = conn.execute("SELECT MAX(date) FROM daily_metrics").fetchone()[0]
    end = date.fromisoformat(newest)
    start = end - timedelta(days=DEFAULT_DAYS - 1)
    return start.isoformat(), end.isoformat()


def campaign_report(
    conn: sqlite3.Connection,
    start: str,
    end: str,
    platform: str | None = None,
    status: str | None = None,
    campaign_type: str | None = None,
) -> dict:
    """Sum each campaign's days in [start, end] and add a totals row."""
    sql = CAMPAIGNS_SQL
    params = [start, end]

    # Add only the filters that were given. The values still go through "?".
    filters = []
    if platform:
        filters.append("c.platform = ?")
        params.append(platform)
    if status:
        filters.append("c.status = ?")
        params.append(status)
    if campaign_type:
        filters.append("c.campaign_type = ?")
        params.append(campaign_type)
    if filters:
        sql += " WHERE " + " AND ".join(filters)

    sql += " GROUP BY c.platform, c.campaign_id ORDER BY spend DESC"

    campaigns = []
    for row in conn.execute(sql, params):
        campaign = dict(row)
        campaign["ctr"] = calculate_ctr(campaign["clicks"], campaign["impressions"])
        campaigns.append(campaign)

    return {"start": start, "end": end, "campaigns": campaigns, "totals": totals_of(campaigns)}


def totals_of(campaigns: list[dict]) -> dict:
    """Add up the rows. CTR comes from the summed clicks and impressions, never an average of CTRs."""
    spend = sum(c["spend"] for c in campaigns)
    impressions = sum(c["impressions"] for c in campaigns)
    clicks = sum(c["clicks"] for c in campaigns)
    return {
        "spend": spend,
        "impressions": impressions,
        "clicks": clicks,
        "ctr": calculate_ctr(clicks, impressions),
        # EUR from sales campaigns only: leads campaigns have no value (None)
        "conversion_value": sum(c["conversion_value"] or 0 for c in campaigns),
        # purchases and leads together
        "conversions": sum(c["conversions"] or 0 for c in campaigns),
        # leads alone: shown next to the value, since a lead has no EUR value
        "leads": sum(c["conversions"] or 0 for c in campaigns if c["campaign_type"] == "leads"),
    }


@router.get("/campaigns")
def get_campaigns(
    start: date | None = None,
    end: date | None = None,
    platform: Literal["google", "meta"] | None = None,
    status: Literal["active", "paused", "created", "failed"] | None = None,
    campaign_type: Literal["pmax", "search", "sales", "leads"] | None = None,
    conn: sqlite3.Connection = Depends(get_connection),
) -> dict:
    default_start, default_end = default_date_range(conn)
    return campaign_report(
        conn,
        start=start.isoformat() if start else default_start,
        end=end.isoformat() if end else default_end,
        platform=platform,
        status=status,
        campaign_type=campaign_type,
    )
