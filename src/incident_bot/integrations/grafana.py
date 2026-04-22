"""Grafana integration — fetch panel snapshots that match a service."""
import urllib.parse
from datetime import datetime, timedelta, timezone

import httpx

from ..config import get_settings


async def fetch_panel_snapshot(
    service_name: str,
    time_window_minutes: int = 30,
) -> tuple[str, str]:
    """Return (snapshot_image_url, panel_view_url) for a service.

    Uses Grafana's search API to find a dashboard tagged with the service
    name, then builds the /render endpoint URL for the first panel.

    Falls back to a generic 'system health' dashboard if no match.

    Returns:
      (snapshot_image_url, panel_view_url) — both ready to drop into Slack.

    Raises:
      RuntimeError if Grafana is unreachable.
    """
    settings = get_settings()
    headers = {"Authorization": f"Bearer {settings.grafana_api_key}"}

    # 1. Find a dashboard tagged with this service
    async with httpx.AsyncClient(timeout=5.0, headers=headers) as client:
        search = await client.get(
            f"{settings.grafana_base_url}/api/search",
            params={"tag": service_name, "type": "dash-db", "limit": 1},
        )
        search.raise_for_status()
        results = search.json()

    if results:
        dashboard = results[0]
    else:
        # Fallback: search for 'system-health' dashboard
        async with httpx.AsyncClient(timeout=5.0, headers=headers) as client:
            fb = await client.get(
                f"{settings.grafana_base_url}/api/search",
                params={"query": "system-health", "type": "dash-db", "limit": 1},
            )
            fb.raise_for_status()
            fb_results = fb.json()
        if not fb_results:
            raise RuntimeError("no dashboard match + no system-health fallback")
        dashboard = fb_results[0]

    # 2. Build URLs
    now = datetime.now(timezone.utc)
    start = now - timedelta(minutes=time_window_minutes)
    from_ms = int(start.timestamp() * 1000)
    to_ms = int(now.timestamp() * 1000)

    dash_uid = dashboard["uid"]
    dash_slug = dashboard["uri"].split("/")[-1] if "uri" in dashboard else dashboard.get("url", "").split("/")[-1]

    # Render endpoint produces a PNG. panelId=1 grabs the first panel; in real
    # use, store a panel-id-per-service map in config.
    snapshot_url = (
        f"{settings.grafana_base_url}/render/d-solo/{dash_uid}/{dash_slug}"
        f"?orgId=1&panelId=1&from={from_ms}&to={to_ms}&width=1000&height=500"
        f"&theme=dark&render=png"
    )

    # Direct dashboard link for click-through
    panel_url = (
        f"{settings.grafana_base_url}/d/{dash_uid}/{dash_slug}"
        f"?orgId=1&from={from_ms}&to={to_ms}"
    )

    return snapshot_url, panel_url
