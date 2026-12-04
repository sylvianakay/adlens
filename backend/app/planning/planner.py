"""Build a media plan from the form, with fixed rules and text templates (no LLM, no API key)."""

from app.planning.schema import BudgetSplit, MediaPlan, PlanRequest, to_cents

# Share of the daily budget that goes to Google, in percent. Meta gets the rest.
# Sales: Google first (people searching to buy). Leads: Meta first (cheap sign-up forms).
GOOGLE_SHARE_PERCENT = {"sales": 60, "leads": 40}


def split_budget(daily_budget: float, objective: str) -> BudgetSplit:
    """Split in whole cents. Meta gets "total minus Google", so the two always add up exactly."""
    total_cents = to_cents(daily_budget)
    google_cents = total_cents * GOOGLE_SHARE_PERCENT[objective] // 100
    meta_cents = total_cents - google_cents
    return BudgetSplit(google=google_cents / 100, meta=meta_cents / 100)


def make_plan(request: PlanRequest) -> MediaPlan:
    """The whole plan. MediaPlan checks it (text lengths, budget split) when it is created."""
    categories = request.product_categories
    return MediaPlan(
        objective=request.objective,
        daily_budget=to_cents(request.daily_budget) / 100,
        geo=[request.country],
        product_categories=categories,
        budget_split=split_budget(request.daily_budget, request.objective),
        creative={
            "headlines": headlines_for(request.objective, categories[0]),
            "descriptions": descriptions_for(request.objective, categories),
            "primary_text": primary_text_for(request.objective, categories),
        },
        keywords=keywords_for(request.objective, categories),
    )


def headlines_for(objective: str, category: str) -> list[str]:
    """Up to 5 headlines of at most 30 characters.
    The last three never mention the category, so a long category name still leaves 3."""
    if objective == "sales":
        candidates = [
            f"Shop {category}",
            f"New {category} Range",
            "Top Brands, Great Prices",
            "Fast Delivery to Your Door",
            "Shop the New Season",
        ]
    else:
        candidates = [
            f"{category} Offers for You",
            f"Get {category} News First",
            "Join Our Newsletter",
            "Sign Up in Seconds",
            "Exclusive Member Offers",
        ]
    return [headline for headline in candidates if len(headline) <= 30]


def descriptions_for(objective: str, categories: list[str]) -> list[str]:
    """Exactly 2 descriptions of at most 90 characters."""
    names = ", ".join(categories)
    if objective == "sales":
        first = fit(f"Discover {names} at great prices. Order online today.", "Discover our range at great prices. Order online today.")
        second = "Fast delivery and easy returns on every order."
    else:
        first = fit(f"Sign up for news and offers on {names}.", "Sign up for our latest news and offers.")
        second = "It takes 30 seconds. Unsubscribe at any time."
    return [first, second]


def primary_text_for(objective: str, categories: list[str]) -> str:
    names = ", ".join(categories)
    if objective == "sales":
        return f"Find the {names} you need, delivered fast."
    return f"Be the first to hear about new {names} and member offers. Sign up today."


def keywords_for(objective: str, categories: list[str]) -> list[str]:
    keywords = []
    for category in categories:
        name = category.lower()
        keywords.append(name)
        keywords.append(f"buy {name}" if objective == "sales" else f"{name} offers")
    return keywords


def fit(text: str, fallback: str, limit: int = 90) -> str:
    """Use the text if it is short enough, otherwise a shorter general one."""
    return text if len(text) <= limit else fallback
