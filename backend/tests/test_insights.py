from fastapi.testclient import TestClient

from app.api.campaigns import campaign_report
from app.database import get_connection
from app.insights.rules import LOW_CTR_RATIO, MIN_IMPRESSIONS, low_ctr_insights, platform_average_ctr
from app.main import app

PERIOD = "23 Nov to 29 Nov 2026"


def campaign(campaign_id: str, impressions: int, clicks: int, platform: str = "meta") -> dict:
    """A small campaign row, shaped like the rows of GET /campaigns."""
    return {
        "platform": platform,
        "campaign_id": campaign_id,
        "campaign_name": f"Campaign {campaign_id}",
        "impressions": impressions,
        "clicks": clicks,
    }


def flagged_ids(campaigns: list[dict]) -> list[str]:
    return [i["campaign_id"] for i in low_ctr_insights(campaigns, PERIOD)]


def test_the_rule_uses_half_the_average_and_1000_impressions():
    assert LOW_CTR_RATIO == 0.5
    assert MIN_IMPRESSIONS == 1000


def test_platform_average_comes_from_sums():
    # 10/1000 = 1% and 300/10000 = 3%. Average of CTRs would be 2%; from sums it is 310/11000 = 2.82%
    averages = platform_average_ctr([campaign("a", 1000, 10), campaign("b", 10000, 300)])
    assert averages["meta"] == 310 / 11000


def test_campaign_below_half_the_average_is_flagged():
    # Average 39/2000 = 1.95%, half is 0.975%. Campaign "low" has 0.9%.
    assert flagged_ids([campaign("low", 1000, 9), campaign("ok", 1000, 30)]) == ["low"]


def test_campaign_exactly_at_half_is_not_flagged():
    # Average 40/2000 = 2%, half is 1%. Campaign "edge" has exactly 1%: not less than half.
    assert flagged_ids([campaign("edge", 1000, 10), campaign("ok", 1000, 30)]) == []


def test_campaign_with_too_few_impressions_is_skipped():
    # 0 clicks would be a CTR of 0%, but 999 impressions is too few to judge
    assert flagged_ids([campaign("small", 999, 0), campaign("ok", 1000, 30)]) == []


def test_campaigns_without_impressions_do_not_break_the_rule():
    # New campaigns from Create Campaigns have 0 impressions
    assert flagged_ids([campaign("new", 0, 0), campaign("also-new", 0, 0)]) == []


def test_each_platform_is_compared_with_its_own_average():
    campaigns = [
        campaign("g-high", 1000, 100, platform="google"),  # Google average is high: 10%
        campaign("g-low", 1000, 20, platform="google"),
        campaign("m-1", 1000, 20, platform="meta"),  # 2% is fine next to Meta's own 2%
        campaign("m-2", 1000, 20, platform="meta"),
    ]
    assert flagged_ids(campaigns) == ["g-low"]


def test_insight_has_the_shape_the_brief_asks_for():
    insight = low_ctr_insights([campaign("low", 1000, 9), campaign("ok", 1000, 30)], PERIOD)[0]

    assert insight["campaign_id"] == "low"
    assert insight["issue"] == "Low CTR on Meta"
    assert "Campaign low" in insight["suggestion"]
    assert insight["reason"] == f"CTR 0.90% vs Meta average 1.95% over {PERIOD}, with 1,000 impressions"


# --- The real data, last 7 days ---


def test_real_data_flags_only_meta_fitness_apparel_broad(conn):
    campaigns = campaign_report(conn, "2026-11-23", "2026-11-29")["campaigns"]

    insights = low_ctr_insights(campaigns, PERIOD)

    # Google: Fitness Apparel 1.04% is just above half of 2.04%, so it is not flagged
    assert [i["campaign_name"] for i in insights] == ["Sales | Fitness Apparel | Broad"]
    assert "CTR 0.56% vs Meta average 1.89%" in insights[0]["reason"]


def test_api_returns_the_insights(conn):
    app.dependency_overrides[get_connection] = lambda: conn
    try:
        response = TestClient(app).get("/insights")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert [i["campaign_id"] for i in response.json()] == ["120214857360010474"]  # text, not a number
