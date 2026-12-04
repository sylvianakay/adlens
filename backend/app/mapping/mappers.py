"""Turn one media plan into the request body each ad platform expects.

The bodies are simplified versions of the real APIs. The important differences are kept:
Google counts money in micros (EUR x 1,000,000), Meta in cents (EUR x 100), both as whole numbers.
"""

from app.planning.schema import MediaPlan, to_cents

PLACEHOLDER_URL = "https://example.com/shop"
PLACEHOLDER_IMAGE = "https://example.com/placeholder.jpg"

MICROS_PER_CENT = 10_000  # 1 EUR = 100 cents = 1,000,000 micros

# Leads are not described in the brief's mapper spec; these are the closest standard settings
GOOGLE_BIDDING = {"sales": "MAXIMIZE_CONVERSION_VALUE", "leads": "MAXIMIZE_CONVERSIONS"}
META_OBJECTIVE = {"sales": "OUTCOME_SALES", "leads": "OUTCOME_LEADS"}
META_OPTIMIZATION = {"sales": "OFFSITE_CONVERSIONS", "leads": "LEAD_GENERATION"}


def campaign_name(plan: MediaPlan) -> str:
    """Same style as the existing campaigns, e.g. "Sales | Running Shoes | GR"."""
    categories = ", ".join(plan.product_categories)
    return f"{plan.objective.capitalize()} | {categories} | {', '.join(plan.geo)}"


def map_to_google(plan: MediaPlan) -> dict:
    """A Performance Max campaign with the Google share of the budget and one asset group."""
    name = campaign_name(plan)
    return {
        "campaign": {
            "name": name,
            "advertisingChannelType": "PERFORMANCE_MAX",
            "status": "PAUSED",  # created paused: nothing spends until someone checks it
            "biddingStrategyType": GOOGLE_BIDDING[plan.objective],
            "geoTargets": plan.geo,
        },
        "campaignBudget": {
            # EUR 60.00 -> 6000 cents -> 60,000,000 micros (whole numbers, no float errors)
            "amountMicros": to_cents(plan.budget_split.google) * MICROS_PER_CENT,
            "deliveryMethod": "STANDARD",
        },
        "assetGroup": {
            "name": f"{name} | Assets",
            "finalUrls": [PLACEHOLDER_URL],
            "headlines": plan.creative.headlines,
            "descriptions": plan.creative.descriptions,
        },
    }


def map_to_meta(plan: MediaPlan) -> dict:
    """A campaign with one ad set (geo, Meta share of the budget, broad targeting) and one ad."""
    name = campaign_name(plan)
    return {
        "campaign": {
            "name": name,
            "objective": META_OBJECTIVE[plan.objective],
            "status": "PAUSED",
            "special_ad_categories": [],
        },
        "adset": {
            "name": f"{name} | Broad",
            "daily_budget": to_cents(plan.budget_split.meta),  # EUR 40.00 -> 4000 cents
            "billing_event": "IMPRESSIONS",
            "optimization_goal": META_OPTIMIZATION[plan.objective],
            # Broad: only country and adult age, no interests
            "targeting": {"geo_locations": {"countries": plan.geo}, "age_min": 18},
        },
        "ad": {
            "name": f"{name} | Ad 1",
            "creative": {
                "primary_text": plan.creative.primary_text,
                "headline": plan.creative.headlines[0],
                "image_url": PLACEHOLDER_IMAGE,
                "link_url": PLACEHOLDER_URL,
            },
        },
    }
