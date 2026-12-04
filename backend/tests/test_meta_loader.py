import pytest

from app.config import settings
from app.loading.meta import load_meta, optional_float, parse_meta_row

# The ECB rate we use (see .env.example). Passed in, so the tests do not depend on .env.
RATE = 1.0957

META_FILE = settings.data_path / "meta_ads_insights.csv"


def meta_row(**changes) -> dict:
    """A real row from data/meta_ads_insights.csv (line 2). Every value is text, as csv gives it."""
    row = {
        "date_start": "2026-11-16",
        "date_stop": "2026-11-16",
        "account_id": "act_918273645501",
        "account_currency": "EUR",
        "campaign_id": "120214857360010471",
        "campaign_name": "Sales | Running Shoes | Advantage+",
        "objective": "OUTCOME_SALES",
        "effective_status": "ACTIVE",
        "spend": "183.65",
        "impressions": "20878",
        "clicks": "476",
        "inline_link_clicks": "228",
        "ctr": "2.279912",
        "actions:offsite_conversion.fb_pixel_purchase": "5",
        "action_values:offsite_conversion.fb_pixel_purchase": "451.08",
        "actions:lead": "",
    }
    row.update(changes)
    return row


def test_parse_eur_sales_row():
    row = parse_meta_row(meta_row(), RATE)

    assert row.platform == "meta"
    assert row.campaign_id == "120214857360010471"  # text, every digit kept
    assert row.campaign_type == "sales"
    assert row.status == "active"
    assert row.spend == pytest.approx(183.65)
    assert row.clicks == 476  # "clicks", not inline_link_clicks (228)
    assert row.conversions == 5
    assert row.conversion_value == pytest.approx(451.08)
    assert row.currency_original == "EUR"


def test_usd_row_is_converted_to_eur():
    # Sales | US | Running Shoes, 2026-11-16 (line 114)
    raw = meta_row(
        account_currency="USD",
        spend="147.46",
        **{"action_values:offsite_conversion.fb_pixel_purchase": "584.74"},
    )

    row = parse_meta_row(raw, RATE)

    assert row.spend == pytest.approx(147.46 / RATE)  # about 134.58 EUR
    assert row.conversion_value == pytest.approx(584.74 / RATE)
    assert row.spend_original == pytest.approx(147.46)  # the dollars are kept too
    assert row.currency_original == "USD"
    assert row.currency == "EUR"


def test_leads_row_counts_leads_and_has_no_value():
    # Leads | Gym Membership Partners, 2026-11-16 (line 86): the purchase cells are empty
    raw = meta_row(
        objective="OUTCOME_LEADS",
        **{
            "actions:offsite_conversion.fb_pixel_purchase": "",
            "action_values:offsite_conversion.fb_pixel_purchase": "",
            "actions:lead": "8",
        },
    )

    row = parse_meta_row(raw, RATE)

    assert row.campaign_type == "leads"
    assert row.conversions == 8
    assert row.conversion_value is None  # not reported, not zero


def test_reported_zero_stays_zero():
    # Sales | Kids Sportswear, 2026-11-27 (line 83): no impressions, and Meta wrote 0 purchases
    raw = meta_row(
        spend="0.00",
        impressions="0",
        clicks="0",
        **{
            "actions:offsite_conversion.fb_pixel_purchase": "0",
            "action_values:offsite_conversion.fb_pixel_purchase": "0.00",
        },
    )

    row = parse_meta_row(raw, RATE)

    assert row.conversions == 0  # a real 0, not None
    assert row.ctr == 0.0


def test_optional_float():
    assert optional_float("") is None
    assert optional_float("0") == 0.0
    assert optional_float("451.08") == 451.08


def test_unknown_currency_is_rejected():
    with pytest.raises(ValueError):
        parse_meta_row(meta_row(account_currency="GBP"), RATE)


def test_load_meta_skips_the_total_line():
    rows = load_meta(META_FILE, RATE)

    # 141 lines after the header: 140 days of campaigns + 1 "Total"
    assert len(rows) == 140
    assert all(row.campaign_name != "Total" for row in rows)


def test_loaded_rows_add_up_to_the_total_line():
    rows = load_meta(META_FILE, RATE)

    # The "Total" line of the file says 2,019,356 impressions and 39,170 clicks
    assert sum(row.impressions for row in rows) == 2019356
    assert sum(row.clicks for row in rows) == 39170


def test_meta_seven_day_totals_in_eur():
    rows = load_meta(META_FILE, RATE)
    last_7_days = [row for row in rows if row.date >= "2026-11-23"]

    spend = sum(row.spend for row in last_7_days)
    value = sum(row.conversion_value for row in last_7_days if row.conversion_value is not None)
    leads = sum(row.conversions for row in last_7_days if row.campaign_type == "leads")

    assert spend == pytest.approx(6654.52, abs=0.01)
    assert value == pytest.approx(18052.16, abs=0.01)
    assert leads == 130


def test_us_running_shoes_seven_day_spend():
    rows = load_meta(META_FILE, RATE)

    dollars = sum(
        row.spend_original
        for row in rows
        if row.campaign_name == "Sales | US | Running Shoes" and row.date >= "2026-11-23"
    )
    euros = sum(
        row.spend
        for row in rows
        if row.campaign_name == "Sales | US | Running Shoes" and row.date >= "2026-11-23"
    )

    assert dollars == pytest.approx(887.47)
    assert euros == pytest.approx(809.96, abs=0.01)
