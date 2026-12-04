"""Turn Meta Ads CSV rows into MetricRows."""

import csv
import logging
from pathlib import Path

from app.loading.models import MetricRow

logger = logging.getLogger(__name__)

# Meta's names -> our unified names
META_STATUS = {"ACTIVE": "active", "PAUSED": "paused"}
META_OBJECTIVE = {"OUTCOME_SALES": "sales", "OUTCOME_LEADS": "leads"}

# The long column names in the CSV
PURCHASES = "actions:offsite_conversion.fb_pixel_purchase"
PURCHASE_VALUE = "action_values:offsite_conversion.fb_pixel_purchase"
LEADS = "actions:lead"


def optional_float(text: str) -> float | None:
    """An empty cell means "not reported", so it becomes None. A written 0 stays 0."""
    if text == "":
        return None
    return float(text)


def parse_meta_row(raw: dict, eur_usd_rate: float) -> MetricRow:
    """Turn one CSV row (a dict of strings) into a MetricRow, with money in EUR."""
    currency = raw["account_currency"]
    if currency == "EUR":
        rate = 1.0
    elif currency == "USD":
        rate = eur_usd_rate  # 1 EUR = 1.0957 USD, so USD / rate = EUR
    else:
        raise ValueError(f"Unexpected Meta currency: {currency}")

    spend_original = float(raw["spend"])
    campaign_type = META_OBJECTIVE[raw["objective"]]

    if campaign_type == "leads":
        # Lead campaigns count leads; they have no money value
        conversions = optional_float(raw[LEADS])
        conversion_value = None
    else:
        conversions = optional_float(raw[PURCHASES])
        purchase_value = optional_float(raw[PURCHASE_VALUE])
        conversion_value = None if purchase_value is None else purchase_value / rate

    return MetricRow(
        platform="meta",
        campaign_id=raw["campaign_id"],  # kept as text: the number is too long for JavaScript
        campaign_name=raw["campaign_name"],
        campaign_type=campaign_type,
        status=META_STATUS[raw["effective_status"]],
        date=raw["date_start"],
        spend=spend_original / rate,
        impressions=int(raw["impressions"]),
        clicks=int(raw["clicks"]),  # all clicks, the same number Meta's own ctr uses
        conversions=conversions,
        conversion_value=conversion_value,
        spend_original=spend_original,
        currency_original=currency,
    )


def load_meta(path: Path, eur_usd_rate: float) -> list[MetricRow]:
    """Read the whole Meta CSV, skipping the summary line at the bottom."""
    rows = []
    with open(path, encoding="utf-8", newline="") as f:
        for raw in csv.DictReader(f):
            # The last line is "Total": the sum of all rows, with no campaign_id.
            # Keeping it would count every number twice.
            if raw["campaign_id"] == "":
                logger.info("Skipped a Meta row without campaign_id: %s", raw["campaign_name"])
                continue
            rows.append(parse_meta_row(raw, eur_usd_rate))
    return rows
