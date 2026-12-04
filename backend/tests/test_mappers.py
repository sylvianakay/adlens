from app.mapping.mappers import PLACEHOLDER_URL, map_to_google, map_to_meta
from app.planning.planner import make_plan
from app.planning.schema import PlanRequest


def plan_for(objective: str, daily_budget: float):
    request = PlanRequest(objective=objective, daily_budget=daily_budget, product_categories=["Running Shoes"])
    return make_plan(request)


# --- Google ---


def test_google_sales_campaign():
    plan = plan_for("sales", 100)

    body = map_to_google(plan)

    assert body["campaign"]["name"] == "Sales | Running Shoes | GR"
    assert body["campaign"]["advertisingChannelType"] == "PERFORMANCE_MAX"
    assert body["campaign"]["biddingStrategyType"] == "MAXIMIZE_CONVERSION_VALUE"
    assert body["campaign"]["geoTargets"] == ["GR"]
    assert body["campaignBudget"]["amountMicros"] == 60_000_000  # EUR 60 in micros
    assert body["assetGroup"]["headlines"] == plan.creative.headlines
    assert body["assetGroup"]["descriptions"] == plan.creative.descriptions
    assert body["assetGroup"]["finalUrls"] == [PLACEHOLDER_URL]


def test_google_leads_campaign():
    body = map_to_google(plan_for("leads", 100))

    assert body["campaign"]["biddingStrategyType"] == "MAXIMIZE_CONVERSIONS"
    assert body["campaignBudget"]["amountMicros"] == 40_000_000  # leads: Google gets 40%


# --- Meta ---


def test_meta_sales_campaign():
    plan = plan_for("sales", 100)

    body = map_to_meta(plan)

    assert body["campaign"]["objective"] == "OUTCOME_SALES"
    assert body["adset"]["daily_budget"] == 4000  # EUR 40 in cents
    assert body["adset"]["targeting"]["geo_locations"]["countries"] == ["GR"]
    assert body["ad"]["creative"]["primary_text"] == plan.creative.primary_text
    assert body["ad"]["creative"]["headline"] == plan.creative.headlines[0]


def test_meta_leads_campaign():
    body = map_to_meta(plan_for("leads", 100))

    assert body["campaign"]["objective"] == "OUTCOME_LEADS"
    assert body["adset"]["daily_budget"] == 6000  # leads: Meta gets 60%


# --- Money units ---


def test_odd_budget_is_exact_in_both_units():
    plan = plan_for("sales", 99.99)  # Google 59.99, Meta 40.00

    micros = map_to_google(plan)["campaignBudget"]["amountMicros"]
    cents = map_to_meta(plan)["adset"]["daily_budget"]

    assert micros == 59_990_000
    assert cents == 4000
    assert isinstance(micros, int) and isinstance(cents, int)  # whole numbers, as the APIs want
    # Nothing lost or added. Compared in whole cents: as floats, 59.99 + 40.0 is not exactly 99.99
    assert micros // 10_000 + cents == 9999
