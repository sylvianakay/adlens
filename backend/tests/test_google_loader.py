import json
import logging

import pytest

from app.config import settings
from app.loading.google import load_google, parse_google_row

GOOGLE_FILE = settings.data_path / "google_ads_campaigns.json"

# Real rows copied from data/google_ads_campaigns.json

RUNNING_SHOES_2026_11_16 = {
    "customer": {"id": "7341982265", "currencyCode": "EUR"},
    "campaign": {
        "resourceName": "customers/7341982265/campaigns/21458730011",
        "id": "21458730011",
        "name": "PMax | Running Shoes",
        "advertisingChannelType": "PERFORMANCE_MAX",
        "status": "ENABLED",
    },
    "metrics": {
        "costMicros": "36600000",
        "impressions": "9912",
        "clicks": "120",
        "conversions": 4.0,
        "conversionsValue": 397.97,
    },
    "segments": {"date": "2026-11-16"},
}

GYM_EQUIPMENT_2026_11_25 = {
    "customer": {"id": "7341982265", "currencyCode": "EUR"},
    "campaign": {
        "resourceName": "customers/7341982265/campaigns/21458730024",
        "id": "21458730024",
        "name": "Search | Gym Equipment",
        "advertisingChannelType": "SEARCH",
        "status": "PAUSED",
    },
    "metrics": {
        "costMicros": "0",
        "impressions": "0",
        "clicks": "0",
        "conversions": 0,
        "conversionsValue": 0,
    },
    "segments": {"date": "2026-11-25"},
}


def test_parse_google_row():
    row = parse_google_row(RUNNING_SHOES_2026_11_16)

    assert row.platform == "google"
    assert row.campaign_id == "21458730011"
    assert row.campaign_name == "PMax | Running Shoes"
    assert row.campaign_type == "pmax"
    assert row.status == "active"
    assert row.date == "2026-11-16"
    assert row.spend == pytest.approx(36.60)  # "36600000" micros
    assert row.impressions == 9912  # a number, not the text "9912"
    assert row.clicks == 120
    assert row.conversions == pytest.approx(4.0)
    assert row.conversion_value == pytest.approx(397.97)
    assert row.currency == "EUR"


def test_parse_paused_search_row():
    row = parse_google_row(GYM_EQUIPMENT_2026_11_25)

    assert row.campaign_type == "search"
    assert row.status == "paused"
    assert row.spend == 0.0
    assert row.ctr == 0.0  # no impressions that day


def test_non_eur_google_row_is_rejected():
    usd_row = {**RUNNING_SHOES_2026_11_16, "customer": {"id": "1", "currencyCode": "USD"}}

    with pytest.raises(ValueError):
        parse_google_row(usd_row)


def test_load_google_drops_the_duplicate_row():
    rows = load_google(GOOGLE_FILE)

    # The file has 141 rows; Sports Bags appears twice on 2026-11-25
    assert len(rows) == 140


def test_load_google_finds_ten_campaigns():
    rows = load_google(GOOGLE_FILE)

    campaign_ids = {row.campaign_id for row in rows}
    assert len(campaign_ids) == 10


def test_sports_bags_seven_day_spend():
    rows = load_google(GOOGLE_FILE)

    # Last 7 days of data: 2026-11-23 .. 2026-11-29
    spend = sum(
        row.spend
        for row in rows
        if row.campaign_id == "21458730012" and row.date >= "2026-11-23"
    )
    assert spend == pytest.approx(167.08)  # 201.59 if the duplicate were counted


def test_duplicate_is_logged(caplog):
    with caplog.at_level(logging.WARNING):
        load_google(GOOGLE_FILE)

    assert "exact duplicate" in caplog.text
    assert "21458730012" in caplog.text


def test_conflicting_rows_keep_the_last_one(tmp_path):
    later_row = {**RUNNING_SHOES_2026_11_16, "metrics": {**RUNNING_SHOES_2026_11_16["metrics"], "clicks": "999"}}
    path = tmp_path / "google.json"
    path.write_text(json.dumps({"results": [RUNNING_SHOES_2026_11_16, later_row]}))

    rows = load_google(path)

    assert len(rows) == 1
    assert rows[0].clicks == 999
