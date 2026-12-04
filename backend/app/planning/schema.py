"""The media plan: one plan for both platforms, before any platform-specific details."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

# Less than this per platform per day is not worth running
MIN_PLATFORM_BUDGET = 5.0  # EUR

# Text limits of the ad platforms
Headline = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=90)]
Category = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def to_cents(euros: float) -> int:
    """Money is compared in whole cents: 0.1 + 0.2 is not exactly 0.3 as a float."""
    return round(euros * 100)


class PlanRequest(BaseModel):
    """What the user fills in on the Create Campaigns form."""

    # The example shown on the /docs page
    model_config = {
        "json_schema_extra": {
            "examples": [
                {"objective": "sales", "daily_budget": 100, "product_categories": ["Running Shoes"], "country": "GR"}
            ]
        }
    }

    objective: Literal["sales", "leads"]
    daily_budget: float = Field(gt=0)  # EUR
    product_categories: list[Category] = Field(min_length=1)
    country: str = Field(default="GR", pattern=r"^[A-Z]{2}$")  # two-letter code, e.g. GR


class BudgetSplit(BaseModel):
    """Money per platform, in EUR per day. Not percentages."""

    google: float
    meta: float


class Creative(BaseModel):
    headlines: list[Headline] = Field(min_length=3, max_length=5)
    descriptions: list[Description] = Field(min_length=2, max_length=2)
    primary_text: str = Field(min_length=1)


class MediaPlan(BaseModel):
    objective: Literal["sales", "leads"]
    daily_budget: float = Field(gt=0)
    geo: list[str] = Field(min_length=1)
    product_categories: list[Category] = Field(min_length=1)
    budget_split: BudgetSplit
    creative: Creative
    keywords: list[str]

    @model_validator(mode="after")
    def check_budget_split(self) -> "MediaPlan":
        """Runs after the fields are checked: the two shares must add up to the daily budget."""
        google, meta = self.budget_split.google, self.budget_split.meta
        if to_cents(google) + to_cents(meta) != to_cents(self.daily_budget):
            raise ValueError("budget_split must add up to daily_budget")
        if min(google, meta) < MIN_PLATFORM_BUDGET:
            raise ValueError(f"each platform needs at least EUR {MIN_PLATFORM_BUDGET:.2f} per day")
        return self
