"""Test fixtures."""
import os
import pytest

# Set fake env vars BEFORE importing app/config
os.environ.setdefault("SLACK_BOT_TOKEN", "xoxb-test-token")
os.environ.setdefault("SLACK_SIGNING_SECRET", "test-signing-secret")
os.environ.setdefault("SLACK_INCIDENT_CHANNEL", "C0TEST")
os.environ.setdefault("PAGERDUTY_WEBHOOK_SECRET", "test-pd-secret")
os.environ.setdefault("GRAFANA_BASE_URL", "https://grafana.test")
os.environ.setdefault("GRAFANA_API_KEY", "test-grafana-key")
os.environ.setdefault("JIRA_BASE_URL", "https://test.atlassian.net")
os.environ.setdefault("JIRA_EMAIL", "test@example.com")
os.environ.setdefault("JIRA_API_TOKEN", "test-jira-token")
os.environ.setdefault("JIRA_PROJECT_KEY", "TST")


@pytest.fixture
def sample_pagerduty_payload():
    """A minimal valid PagerDuty v3 webhook payload."""
    return {
        "event": {
            "data": {
                "id": "PINCIDENT123",
                "incident_number": 1234,
                "title": "API error rate > 5% for 5 min",
                "description": "Error rate spiked at 10:32 UTC",
                "urgency": "high",
                "status": "triggered",
                "service": {"id": "PSVC1", "summary": "checkout-api"},
                "html_url": "https://example.pagerduty.com/incidents/PINCIDENT123",
                "created_at": "2026-05-13T10:32:00Z",
            }
        }
    }
