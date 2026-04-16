"""Slack integration — post threaded incident messages."""
import logging

from slack_sdk.web.async_client import AsyncWebClient
from slack_sdk.errors import SlackApiError

from ..config import get_settings
from ..models import IncidentContext, SlackMessage

logger = logging.getLogger(__name__)


def _build_blocks(ctx: IncidentContext) -> list[dict]:
    """Build the Slack Block Kit message for an incident."""
    inc = ctx.incident

    blocks: list[dict] = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": f":rotating_light: {inc.severity} — {inc.title}",
            },
        },
        {
            "type": "section",
            "fields": [
                {"type": "mrkdwn", "text": f"*Service*\n{inc.service_name}"},
                {"type": "mrkdwn", "text": f"*Urgency*\n{inc.urgency}"},
                {"type": "mrkdwn", "text": f"*Status*\n{inc.status}"},
                {"type": "mrkdwn", "text": f"*Triggered*\n{inc.created_at}"},
            ],
        },
    ]

    if inc.description:
        blocks.append(
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*Description*\n{inc.description}"},
            }
        )

    # Action buttons
    elements = []
    elements.append(
        {
            "type": "button",
            "text": {"type": "plain_text", "text": "View on PagerDuty"},
            "url": inc.html_url,
        }
    )
    if ctx.grafana_panel_url:
        elements.append(
            {
                "type": "button",
                "text": {"type": "plain_text", "text": "Grafana panel"},
                "url": ctx.grafana_panel_url,
            }
        )
    if ctx.jira:
        elements.append(
            {
                "type": "button",
                "text": {"type": "plain_text", "text": f"Jira: {ctx.jira.key}"},
                "url": ctx.jira.browse_url,
            }
        )
    # Primary CTA — ack
    elements.append(
        {
            "type": "button",
            "text": {"type": "plain_text", "text": "Acknowledge"},
            "style": "primary",
            "value": inc.id,
            "action_id": "ack_incident",
        }
    )
    blocks.append({"type": "actions", "elements": elements})

    # Grafana snapshot as an image (if we have one)
    if ctx.grafana_snapshot_url:
        blocks.append(
            {
                "type": "image",
                "image_url": ctx.grafana_snapshot_url,
                "alt_text": f"{inc.service_name} metrics, last 30 min",
            }
        )

    return blocks


async def post_incident_message(ctx: IncidentContext) -> SlackMessage:
    """Post the incident message to the configured channel."""
    settings = get_settings()
    client = AsyncWebClient(token=settings.slack_bot_token)

    blocks = _build_blocks(ctx)

    try:
        resp = await client.chat_postMessage(
            channel=settings.slack_incident_channel,
            text=f"{ctx.incident.severity} incident — {ctx.incident.title}",
            blocks=blocks,
        )
    except SlackApiError as e:
        logger.exception(f"Slack post failed: {e.response}")
        raise

    return SlackMessage(
        channel=resp["channel"],
        ts=resp["ts"],
    )
