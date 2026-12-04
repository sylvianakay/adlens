"""The unified schema: one campaign on one day, the same shape for every platform."""

from dataclasses import dataclass


def calculate_ctr(clicks: int, impressions: int) -> float:
    """CTR as a fraction (0.0228 means 2.28%). It is 0 when there are no impressions."""
    if impressions == 0:
        return 0.0
    return clicks / impressions


@dataclass
class MetricRow:
    platform: str  # google or meta
    campaign_id: str  # always text: Meta IDs are too long for JavaScript numbers
    campaign_name: str
    campaign_type: str  # "pmax", "search", "sales" or "leads"
    status: str  # "active" or "paused"
    date: str  # "YYYY-MM-DD"
    spend: float  # in EUR
    impressions: int
    clicks: int
    conversions: float | None  # None means the platform does not report it
    conversion_value: float | None  # in EUR; None means not reported
    spend_original: float  # the amount in the file, before any currency conversion
    currency_original: str  # "EUR" or "USD"
    currency: str = "EUR"

    @property
    def ctr(self) -> float:
        return calculate_ctr(self.clicks, self.impressions)
