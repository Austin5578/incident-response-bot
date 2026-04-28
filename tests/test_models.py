"""Tests for the pydantic models."""
from src.incident_bot.models import JiraIssue, PagerDutyIncident


def test_pagerduty_incident_parses_minimal_payload(sample_pagerduty_payload):
    data = sample_pagerduty_payload["event"]["data"]
    inc = PagerDutyIncident.model_validate(data)
    assert inc.id == "PINCIDENT123"
    assert inc.service_name == "checkout-api"
    assert inc.severity == "P1"  # high urgency → P1


def test_pagerduty_incident_low_urgency_is_p3(sample_pagerduty_payload):
    data = sample_pagerduty_payload["event"]["data"]
    data["urgency"] = "low"
    inc = PagerDutyIncident.model_validate(data)
    assert inc.severity == "P3"


def test_jira_issue_browse_url_derives_from_self():
    issue = JiraIssue(
        key="OPS-1234",
        self="https://test.atlassian.net/rest/api/3/issue/OPS-1234",
    )
    assert issue.browse_url == "https://test.atlassian.net/browse/OPS-1234"


def test_pagerduty_missing_service_summary_falls_back():
    inc = PagerDutyIncident.model_validate({
        "id": "X",
        "incident_number": 1,
        "title": "t",
        "urgency": "low",
        "status": "triggered",
        "service": {},
        "html_url": "https://x",
        "created_at": "2026-01-01T00:00:00Z",
    })
    assert inc.service_name == "unknown-service"
