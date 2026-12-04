"""Turn Google Ads rows into MetricRows."""

from app.loading.models import MetricRow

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
