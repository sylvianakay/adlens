"""Send a media plan to both platforms (mocked) and record what happened."""

import json
import logging
import sqlite3
import uuid
from datetime import datetime, timezone

from app.mapping.mappers import campaign_name, map_to_google, map_to_meta
from app.planning.schema import MediaPlan

logger = logging.getLogger(__name__)


class PlatformError(Exception):
    """The platform refused the request or could not be reached."""


def send_to_platform(platform: str, body: dict, simulate_failure: str) -> str:
    """Pretend to call the platform's API. Returns the new campaign's ID."""
    logger.info("Mock %s API request: %s", platform, json.dumps(body))
    if simulate_failure == platform:
        raise PlatformError(f"{platform} API is unavailable (simulated failure)")
    return f"mock-{platform}-{uuid.uuid4().hex[:8]}"


def launch_plan(conn: sqlite3.Connection, plan: MediaPlan, simulate_failure: str = "none") -> list[dict]:
    """Create the campaign on Google and on Meta. One failing does not stop the other."""
    name = campaign_name(plan)
    attempts = [
        # platform, request body, campaign type as the dashboard shows it
        ("google", map_to_google(plan), "pmax"),
        ("meta", map_to_meta(plan), plan.objective),
    ]

    results = []
    for platform, body, campaign_type in attempts:
        try:
            campaign_id = send_to_platform(platform, body, simulate_failure)
            result, error = "created", None
        except PlatformError as e:
            campaign_id, result, error = None, "failed", str(e)
            logger.warning("Creating the %s campaign failed: %s", platform, error)

        save_attempt(conn, platform, campaign_id, name, campaign_type, result, error, body)
        results.append(
            {"platform": platform, "result": result, "campaign_id": campaign_id, "name": name, "error": error}
        )

    conn.commit()
    return results


def save_attempt(conn, platform, campaign_id, name, campaign_type, result, error, body) -> None:
    """Keep every attempt. A created campaign also goes into the dashboard, with no metrics yet."""
    conn.execute(
        """
        INSERT INTO created_campaigns
            (platform, campaign_id, name, campaign_type, result, error, request_body, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (platform, campaign_id, name, campaign_type, result, error, json.dumps(body),
         datetime.now(timezone.utc).isoformat()),
    )
    if result == "created":
        conn.execute(
            "INSERT INTO campaigns (platform, campaign_id, name, campaign_type, status) VALUES (?, ?, ?, ?, 'paused')",
            (platform, campaign_id, name, campaign_type),
        )
