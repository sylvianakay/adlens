"""GET /insights: run the insight rules on the same numbers the dashboard shows."""

import sqlite3
from datetime import date

from fastapi import APIRouter, Depends

from app.api.campaigns import campaign_report, default_date_range
from app.database import get_connection
from app.insights.rules import low_ctr_insights

router = APIRouter()


@router.get("/insights")
def get_insights(conn: sqlite3.Connection = Depends(get_connection)) -> list[dict]:
    """Always over all campaigns and the last 7 days of data, whatever the table's filters are."""
    start, end = default_date_range(conn)
    report = campaign_report(conn, start, end)
    period = f"{date.fromisoformat(start):%d %b} to {date.fromisoformat(end):%d %b %Y}"
    return low_ctr_insights(report["campaigns"], period)
