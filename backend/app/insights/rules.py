"""Performance insights: rules that find a problem in the numbers and suggest what to do.

The numbers come from code, never from an LLM. Each insight has the shape the brief asks for:
{campaign_id, issue, suggestion, reason}, plus platform and campaign_name for the dashboard.
"""

from app.loading.models import calculate_ctr

# A campaign is flagged when its CTR is below this share of its platform's average CTR
LOW_CTR_RATIO = 0.5
# Too few impressions and the CTR is just noise, so the campaign is skipped
MIN_IMPRESSIONS = 1000

PLATFORM_NAMES = {"google": "Google", "meta": "Meta"}


def platform_average_ctr(campaigns: list[dict]) -> dict[str, float]:
    """CTR of each platform from its summed clicks and impressions (never an average of CTRs)."""
    clicks: dict[str, int] = {}
    impressions: dict[str, int] = {}
    for c in campaigns:
        clicks[c["platform"]] = clicks.get(c["platform"], 0) + c["clicks"]
        impressions[c["platform"]] = impressions.get(c["platform"], 0) + c["impressions"]
    return {platform: calculate_ctr(clicks[platform], impressions[platform]) for platform in clicks}


def low_ctr_insights(campaigns: list[dict], period: str) -> list[dict]:
    """Campaigns whose CTR is less than LOW_CTR_RATIO x their platform's average.

    campaigns: one dict per campaign with platform, campaign_id, campaign_name, impressions and clicks
               (the rows of GET /campaigns). period: words for the reason, e.g. "23 to 29 Nov".
    """
    averages = platform_average_ctr(campaigns)
    insights = []
    for c in campaigns:
        if c["impressions"] < MIN_IMPRESSIONS:
            continue
        ctr = calculate_ctr(c["clicks"], c["impressions"])
        average = averages[c["platform"]]
        if ctr < LOW_CTR_RATIO * average:
            platform = PLATFORM_NAMES[c["platform"]]
            insights.append(
                {
                    "campaign_id": c["campaign_id"],
                    "platform": c["platform"],
                    "campaign_name": c["campaign_name"],
                    "issue": f"Low CTR on {platform}",
                    "suggestion": f"Refresh the ads or narrow the audience of {c['campaign_name']}",
                    "reason": (
                        f"CTR {ctr:.2%} vs {platform} average {average:.2%} over {period}, "
                        f"with {c['impressions']:,} impressions"
                    ),
                }
            )
    return insights
