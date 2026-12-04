import pytest

from app.loading.google import parse_google_row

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
