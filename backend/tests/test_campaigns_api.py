import pytest
from fastapi.testclient import TestClient

from app.api.campaigns import campaign_report, default_date_range
from app.database import get_connection
from app.main import app

# The verified numbers for the last 7 days of data (2026-11-23 .. 2026-11-29)
START, END = "2026-11-23", "2026-11-29"


def by_name(report: dict, name: str) -> dict:
    """Find one campaign in the report by its name."""
    return next(c for c in report["campaigns"] if c["campaign_name"] == name)


def test_default_range_is_the_last_7_days_of_data(conn):
    # Counted from the newest date in the data, not from today
    assert default_date_range(conn) == (START, END)


def test_rows_use_the_field_names_of_the_unified_schema(conn):
    row = campaign_report(conn, START, END)["campaigns"][0]

    for field in ["platform", "campaign_id", "campaign_name", "campaign_type", "status", "currency"]:
        assert field in row
    assert row["currency"] == "EUR"


def test_google_totals(conn):
    totals = campaign_report(conn, START, END, platform="google")["totals"]

    assert totals["spend"] == pytest.approx(3524.31, abs=0.01)
    assert totals["impressions"] == 351210
    assert totals["clicks"] == 7164
    assert totals["ctr"] == pytest.approx(0.0204, abs=0.0001)  # 7164 / 351210, not an average of CTRs
    assert totals["conversion_value"] == pytest.approx(23827.95, abs=0.01)
    assert totals["conversions"] == pytest.approx(325.13, abs=0.01)


def test_all_platforms_totals(conn):
    totals = campaign_report(conn, START, END)["totals"]

    assert totals["spend"] == pytest.approx(10178.83, abs=0.01)
    assert totals["conversion_value"] == pytest.approx(41880.11, abs=0.01)
    assert totals["leads"] == 130  # Meta leads campaigns, counted apart from the EUR value


def test_renamed_campaign_is_one_row_with_the_new_name(conn):
    report = campaign_report(conn, START, END, platform="google")
    running_shoes = by_name(report, "PMax | Running Shoes | GR")

    assert len(report["campaigns"]) == 10
    assert running_shoes["spend"] == pytest.approx(458.63, abs=0.01)
    assert running_shoes["ctr"] == pytest.approx(0.0153, abs=0.0001)


def test_paused_campaign_still_shows_its_spend(conn):
    report = campaign_report(conn, START, END, status="paused")

    assert [c["campaign_name"] for c in report["campaigns"]] == ["Search | Gym Equipment"]
    assert report["campaigns"][0]["spend"] == pytest.approx(73.07, abs=0.01)


def test_leads_campaign_has_leads_and_no_value(conn):
    report = campaign_report(conn, START, END, campaign_type="leads")
    gym = by_name(report, "Leads | Gym Membership Partners")

    assert gym["conversions"] == 55
    assert gym["conversion_value"] is None


def test_day_without_impressions_has_ctr_zero(conn):
    # Sales | Kids Sportswear on 2026-11-27: 0 impressions
    report = campaign_report(conn, "2026-11-27", "2026-11-27", platform="meta")

    kids = by_name(report, "Sales | Kids Sportswear")
    assert kids["impressions"] == 0
    assert kids["ctr"] == 0.0


def test_range_without_data_still_lists_every_campaign(conn):
    # LEFT JOIN: all 20 campaigns appear, with zeros
    report = campaign_report(conn, "2026-12-01", "2026-12-07")

    assert len(report["campaigns"]) == 20
    assert report["totals"]["spend"] == 0


@pytest.fixture
def client(conn):
    """An API client that uses the test database instead of the file on disk."""
    app.dependency_overrides[get_connection] = lambda: conn
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_api_returns_meta_ids_as_text(client):
    response = client.get("/campaigns", params={"platform": "meta"})

    assert response.status_code == 200
    body = response.json()
    assert body["start"] == START
    assert len(body["campaigns"]) == 10
    assert all(isinstance(c["campaign_id"], str) for c in body["campaigns"])


def test_api_rejects_an_unknown_platform(client):
    response = client.get("/campaigns", params={"platform": "tiktok"})

    assert response.status_code == 422


def test_api_accepts_start_and_end(client):
    # One day only: Sales | Kids Sportswear had no impressions on 2026-11-27
    response = client.get("/campaigns", params={"start": "2026-11-27", "end": "2026-11-27", "platform": "meta"})

    body = response.json()
    kids = next(c for c in body["campaigns"] if c["campaign_name"] == "Sales | Kids Sportswear")
    assert body["start"] == "2026-11-27"
    assert body["end"] == "2026-11-27"
    assert kids["impressions"] == 0
