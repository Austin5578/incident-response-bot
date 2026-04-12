"""Drive the full incident-response flow from a parsed PagerDuty incident."""
import logging

from ..models import IncidentContext, PagerDutyIncident
from ..integrations.grafana import fetch_panel_snapshot
from ..integrations.jira import create_incident_issue
from ..integrations.slack import post_incident_message

logger = logging.getLogger(__name__)


async def handle_incident(incident: PagerDutyIncident) -> IncidentContext:
    """Orchestrate the per-incident automation.

    Flow:
      1. Match the alert's service to a Grafana panel + grab a snapshot URL
      2. Create a Jira ticket
      3. Post a threaded Slack message with all of the above linked

    If a step fails, we LOG and continue — partial success is better than
    no incident message at 3 AM.
    """
    ctx = IncidentContext(incident=incident)

    # Step 1: Grafana snapshot — best-effort
    try:
        snapshot_url, panel_url = await fetch_panel_snapshot(
            service_name=incident.service_name,
            time_window_minutes=30,
        )
        ctx.grafana_snapshot_url = snapshot_url
        ctx.grafana_panel_url = panel_url
    except Exception as e:
        logger.warning(f"Grafana snapshot failed: {e}")

    # Step 2: Jira ticket — best-effort
    try:
        ctx.jira = await create_incident_issue(
            summary=f"[{incident.severity}] {incident.title}",
            description=_build_jira_description(ctx),
            severity=incident.severity,
        )
    except Exception as e:
        logger.warning(f"Jira create failed: {e}")

    # Step 3: Slack message — this one we don't want to fail silently
    ctx.slack = await post_incident_message(ctx)

    return ctx


def _build_jira_description(ctx: IncidentContext) -> str:
    incident = ctx.incident
    parts = [
        f"*PagerDuty:* {incident.html_url}",
        f"*Service:* {incident.service_name}",
        f"*Severity:* {incident.severity}",
        f"*Description:* {incident.description or '(none)'}",
    ]
    if ctx.grafana_panel_url:
        parts.append(f"*Grafana dashboard:* {ctx.grafana_panel_url}")
    return "\n".join(parts)
