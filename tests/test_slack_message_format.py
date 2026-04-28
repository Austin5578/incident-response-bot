"""Tests for the Slack message block builder."""
from src.incident_bot.integrations.slack import _build_blocks
from src.incident_bot.models import (
    IncidentContext,
    JiraIssue,
    PagerDutyIncident,
)


def _incident(**overrides) -> PagerDutyIncident:
    return PagerDutyIncident.model_validate({
        "id": "PI1",
        "incident_number": 1,
        "title": "API error rate high",
        "description": "Error rate > 5% sustained 5 min",
        "urgency": "high",
        "status": "triggered",
        "service": {"summary": "checkout-api"},
        "html_url": "https://example.pagerduty.com/incidents/PI1",
        "created_at": "2026-05-13T10:32:00Z",
        **overrides,
    })


def test_blocks_include_severity_in_header():
    ctx = IncidentContext(incident=_incident())
    blocks = _build_blocks(ctx)
    header = blocks[0]
    assert header["type"] == "header"
    assert "P1" in header["text"]["text"]


def test_blocks_include_ack_button_always():
    ctx = IncidentContext(incident=_incident())
    blocks = _build_blocks(ctx)
    action_block = [b for b in blocks if b["type"] == "actions"][0]
    ack = [e for e in action_block["elements"] if e.get("action_id") == "ack_incident"]
    assert len(ack) == 1
    assert ack[0]["style"] == "primary"


def test_blocks_include_jira_button_when_jira_exists():
    ctx = IncidentContext(
        incident=_incident(),
        jira=JiraIssue(key="OPS-5", self="https://test.atlassian.net/rest/api/3/issue/OPS-5"),
    )
    blocks = _build_blocks(ctx)
    action_block = [b for b in blocks if b["type"] == "actions"][0]
    jira_buttons = [
        e for e in action_block["elements"]
        if "Jira: OPS-5" in e.get("text", {}).get("text", "")
    ]
    assert len(jira_buttons) == 1
    assert jira_buttons[0]["url"] == "https://test.atlassian.net/browse/OPS-5"


def test_blocks_include_grafana_image_when_snapshot_url_present():
    ctx = IncidentContext(
        incident=_incident(),
        grafana_snapshot_url="https://grafana.test/render/d-solo/x?panelId=1",
    )
    blocks = _build_blocks(ctx)
    image_blocks = [b for b in blocks if b["type"] == "image"]
    assert len(image_blocks) == 1


def test_low_urgency_renders_p3_in_header():
    ctx = IncidentContext(incident=_incident(urgency="low"))
    blocks = _build_blocks(ctx)
    header = blocks[0]
    assert "P3" in header["text"]["text"]
