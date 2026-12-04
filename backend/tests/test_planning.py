import pytest
from pydantic import ValidationError

from app.planning.planner import make_plan, split_budget
from app.planning.schema import MediaPlan, PlanRequest, to_cents


def a_plan(**changes) -> MediaPlan:
    """A valid plan for EUR 100 of sales, with some fields changed."""
    request = PlanRequest(objective="sales", daily_budget=100, product_categories=["Running Shoes"])
    data = make_plan(request).model_dump()
    data.update(changes)
    return MediaPlan(**data)


# --- Budget split ---


def test_sales_split_is_60_40():
    split = split_budget(100, "sales")
    assert (split.google, split.meta) == (60.0, 40.0)


def test_leads_split_is_40_60():
    split = split_budget(100, "leads")
    assert (split.google, split.meta) == (40.0, 60.0)


def test_odd_budget_still_adds_up_to_the_cent():
    # 60% of 99.99 is 59.994: Google gets 59.99 and Meta gets the rest, 40.00
    split = split_budget(99.99, "sales")

    assert (split.google, split.meta) == (59.99, 40.00)
    assert to_cents(split.google) + to_cents(split.meta) == 9999


# --- The planner ---


def test_plan_follows_the_rules():
    request = PlanRequest(objective="leads", daily_budget=50, product_categories=["Gym Membership"], country="CY")

    plan = make_plan(request)

    assert plan.geo == ["CY"]
    assert plan.budget_split.google == 20.0
    assert plan.budget_split.meta == 30.0
    assert 3 <= len(plan.creative.headlines) <= 5
    assert all(len(h) <= 30 for h in plan.creative.headlines)
    assert len(plan.creative.descriptions) == 2
    assert all(len(d) <= 90 for d in plan.creative.descriptions)
    assert "gym membership offers" in plan.keywords


def test_long_category_name_still_gives_a_valid_plan():
    long_name = "Waterproof Trail Running Shoes for Women"  # too long for a 30-character headline

    plan = make_plan(PlanRequest(objective="sales", daily_budget=100, product_categories=[long_name]))

    assert len(plan.creative.headlines) == 3
    assert all(len(h) <= 30 for h in plan.creative.headlines)


def test_country_defaults_to_greece():
    request = PlanRequest(objective="sales", daily_budget=100, product_categories=["Sports Bags"])
    assert make_plan(request).geo == ["GR"]


# --- Validation: what is refused ---


def test_budget_too_small_for_two_platforms_is_refused():
    # 40% of EUR 10 is EUR 4 for Google: below the EUR 5 minimum
    with pytest.raises(ValidationError):
        make_plan(PlanRequest(objective="leads", daily_budget=10, product_categories=["Gym Membership"]))


def test_split_that_does_not_add_up_is_refused():
    with pytest.raises(ValidationError):
        a_plan(budget_split={"google": 60, "meta": 30})


def test_headline_over_30_characters_is_refused():
    plan = a_plan()
    creative = plan.creative.model_dump()
    creative["headlines"][0] = "A" * 31

    with pytest.raises(ValidationError):
        a_plan(creative=creative)


def test_six_headlines_are_refused():
    creative = a_plan().creative.model_dump()
    creative["headlines"] = ["Shop now"] * 6

    with pytest.raises(ValidationError):
        a_plan(creative=creative)


def test_one_description_is_refused():
    creative = a_plan().creative.model_dump()
    creative["descriptions"] = ["Only one"]

    with pytest.raises(ValidationError):
        a_plan(creative=creative)


def test_country_must_be_on_the_list():
    for bad in ["ZZ", "Greece", ""]:
        with pytest.raises(ValidationError):
            PlanRequest(objective="sales", daily_budget=100, product_categories=["Sports Bags"], country=bad)


def test_country_in_small_letters_is_accepted():
    request = PlanRequest(objective="sales", daily_budget=100, product_categories=["Sports Bags"], country="cy")
    assert request.country == "CY"


def test_empty_categories_are_refused():
    with pytest.raises(ValidationError):
        PlanRequest(objective="sales", daily_budget=100, product_categories=[])
