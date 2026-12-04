"""Turn Google Ads rows into MetricRows."""

import json
import logging
from pathlib import Path

from app.loading.models import MetricRow

logger = logging.getLogger(__name__)

# Google's names -> our unified names
GOOGLE_STATUS = {"ENABLED": "active", "PAUSED": "paused"}
GOOGLE_TYPE = {"PERFORMANCE_MAX": "pmax", "SEARCH": "search"}

# Google sends money in micros: 1 EUR = 1,000,000 micros
MICROS_PER_UNIT = 1_000_000


def parse_google_row(raw: dict) -> MetricRow:
    """Turn one item of the file's "results" list into a MetricRow."""
    campaign = raw["campaign"]
    metrics = raw["metrics"]

    currency = raw["customer"]["currencyCode"]
    if currency != "EUR":
        # Every Google row in the file is EUR. Fail loudly instead of mixing currencies.
        raise ValueError(f"Unexpected Google currency: {currency}")

    # costMicros, impressions and clicks arrive as text, e.g. "36600000"
    spend = int(metrics["costMicros"]) / MICROS_PER_UNIT

    return MetricRow(
        platform="google",
        campaign_id=campaign["id"],
        campaign_name=campaign["name"],
        campaign_type=GOOGLE_TYPE[campaign["advertisingChannelType"]],
        status=GOOGLE_STATUS[campaign["status"]],
        date=raw["segments"]["date"],
        spend=spend,
        impressions=int(metrics["impressions"]),
        clicks=int(metrics["clicks"]),
        conversions=float(metrics["conversions"]),
        conversion_value=float(metrics["conversionsValue"]),
        spend_original=spend,
        currency_original=currency,
    )


def load_google(path: Path) -> list[MetricRow]:
    """Read the whole Google Ads file. Each campaign keeps one row per day."""
    with open(path, encoding="utf-8") as f:
        results = json.load(f)["results"]

    # One entry per (campaign, day). A second row for the same key replaces the first.
    rows_by_key: dict[tuple[str, str], MetricRow] = {}
    for raw in results:
        row = parse_google_row(raw)
        key = (row.campaign_id, row.date)

        if key in rows_by_key:
            if rows_by_key[key] == row:
                logger.warning("Dropped an exact duplicate Google row: campaign %s on %s", *key)
            else:
                logger.warning("Two different Google rows for campaign %s on %s; kept the last one", *key)

        rows_by_key[key] = row

    return list(rows_by_key.values())
