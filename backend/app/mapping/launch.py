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


def send_to_platform(platform: str, body: dict, simulate_failure: str) -> None:
    """Pretend to call the platform's API: log what we would send, fail if asked to."""
    logger.info("Mock %s API request: %s", platform, json.dumps(body))
    if simulate_failure == platform:
        raise PlatformError(f"{platform} API is unavailable (simulated failure)")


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
        # Every attempt gets a mock ID, so a failed one can be listed in the dashboard too
        campaign_id = f"mock-{platform}-{uuid.uuid4().hex[:8]}"
        try:
            send_to_platform(platform, body, simulate_failure)
            status, error = "created", None
        except PlatformError as e:
            status, error = "failed", str(e)
            logger.warning("Creating the %s campaign failed: %s", platform, error)

        save_attempt(conn, platform, campaign_id, name, campaign_type, status, error, body)
        results.append(
            {"platform": platform, "status": status, "campaign_id": campaign_id, "name": name, "error": error}
        )

    conn.commit()
    return results


def save_attempt(conn, platform, campaign_id, name, campaign_type, status, error, body) -> None:
    """Keep the attempt, and show it in the dashboard with its status and no metrics yet."""
    conn.execute(
        """
        INSERT INTO created_campaigns
            (platform, campaign_id, name, campaign_type, status, error, request_body, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (platform, campaign_id, name, campaign_type, status, error, json.dumps(body),
         datetime.now(timezone.utc).isoformat()),
    )
    conn.execute(
        "INSERT INTO campaigns (platform, campaign_id, name, campaign_type, status) VALUES (?, ?, ?, ?, ?)",
        (platform, campaign_id, name, campaign_type, status),
    )
