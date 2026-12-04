import logging

import pytest
from fastapi.testclient import TestClient

from app.api.campaigns import campaign_report
from app.config import settings
from app.database import get_connection, save_rows
from app.loading.google import load_google
from app.main import app
from app.mapping.launch import launch_plan
from app.planning.planner import make_plan
from app.planning.schema import PlanRequest

NEW_NAME = "Sales | Running Shoes | GR"


def a_plan():
    return make_plan(PlanRequest(objective="sales", daily_budget=100, product_categories=["Running Shoes"]))


def campaign_names(conn) -> list[str]:
    return [row["name"] for row in conn.execute("SELECT name FROM campaigns")]


# --- launch_plan ---


def test_both_platforms_are_created(conn):
    results = launch_plan(conn, a_plan())

    assert [r["status"] for r in results] == ["created", "created"]
    assert results[0]["campaign_id"].startswith("mock-google-")
    assert results[1]["campaign_id"].startswith("mock-meta-")
    assert campaign_names(conn).count(NEW_NAME) == 2  # one per platform


def test_new_campaign_shows_in_the_dashboard_with_zero_metrics(conn):
    launch_plan(conn, a_plan())

    report = campaign_report(conn, "2026-11-23", "2026-11-29", platform="google")
    new = next(c for c in report["campaigns"] if c["campaign_name"] == NEW_NAME)

    assert new["status"] == "created"
    assert new["spend"] == 0
    assert new["impressions"] == 0
    assert report["totals"]["spend"] == pytest.approx(3524.31, abs=0.01)  # totals unchanged


def test_google_failing_does_not_stop_meta(conn):
    results = launch_plan(conn, a_plan(), simulate_failure="google")

    google, meta = results
    assert google["status"] == "failed"
    assert "simulated" in google["error"]
    assert meta["status"] == "created"


def test_failed_campaign_shows_in_the_dashboard_as_failed(conn):
    launch_plan(conn, a_plan(), simulate_failure="google")

    report = campaign_report(conn, "2026-11-23", "2026-11-29", status="failed")

    assert [(c["platform"], c["campaign_name"]) for c in report["campaigns"]] == [("google", NEW_NAME)]


def test_failed_attempt_is_recorded(conn):
    launch_plan(conn, a_plan(), simulate_failure="meta")

    rows = conn.execute("SELECT platform, status FROM created_campaigns ORDER BY id").fetchall()
    assert [tuple(row) for row in rows] == [("google", "created"), ("meta", "failed")]


def test_request_body_is_logged(conn, caplog):
    with caplog.at_level(logging.INFO):
        launch_plan(conn, a_plan())

    assert "Mock google API request" in caplog.text
    assert '"amountMicros": 60000000' in caplog.text
    assert '"daily_budget": 4000' in caplog.text


def test_created_campaigns_survive_a_rebuild(conn):
    launch_plan(conn, a_plan())

    save_rows(conn, load_google(settings.data_path / "google_ads_campaigns.json"))  # rebuild the tables

    assert campaign_names(conn).count(NEW_NAME) == 2


# --- The API ---


@pytest.fixture
def client(conn):
    app.dependency_overrides[get_connection] = lambda: conn
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_api_makes_a_plan(client):
    form = {"objective": "sales", "daily_budget": 100, "product_categories": ["Running Shoes"]}

    response = client.post("/plans", json=form)

    assert response.status_code == 200
    assert response.json()["budget_split"] == {"google": 60.0, "meta": 40.0}


def test_api_explains_a_budget_that_is_too_small(client):
    form = {"objective": "leads", "daily_budget": 10, "product_categories": ["Gym Membership"]}

    response = client.post("/plans", json=form)

    assert response.status_code == 422
    assert "at least EUR 5.00" in str(response.json()["detail"])


def test_api_launch_with_a_simulated_failure(client, monkeypatch):
    monkeypatch.setattr(settings, "simulate_failure", "meta")
    plan = client.post("/plans", json={"objective": "sales", "daily_budget": 100, "product_categories": ["Bags"]}).json()

    response = client.post("/plans/launch", json=plan)

    assert response.status_code == 200
    assert [r["status"] for r in response.json()] == ["created", "failed"]


def test_api_rechecks_an_edited_plan(client):
    plan = client.post("/plans", json={"objective": "sales", "daily_budget": 100, "product_categories": ["Bags"]}).json()
    plan["creative"]["headlines"][0] = "A headline that is far too long for Google"  # edited in the preview

    response = client.post("/plans/launch", json=plan)

    assert response.status_code == 422
