"""Jira integration — create incident issues."""
import httpx

from ..config import get_settings
from ..models import JiraIssue


async def create_incident_issue(
    summary: str,
    description: str,
    severity: str = "P3",
) -> JiraIssue:
    """Create a Jira issue in the configured project.

    Returns the created issue's key + self URL. Jira's REST returns these
    plus an id — we use key as the operator-visible handle.
    """
    settings = get_settings()

    payload = {
        "fields": {
            "project": {"key": settings.jira_project_key},
            "summary": summary,
            "description": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": description}],
                    }
                ],
            },
            "issuetype": {"name": "Incident"},
            "priority": {"name": _severity_to_priority(severity)},
            "labels": ["incident-bot", "auto-created"],
        }
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            f"{settings.jira_base_url}/rest/api/3/issue",
            json=payload,
            auth=(settings.jira_email, settings.jira_api_token),
        )
        resp.raise_for_status()
        data = resp.json()

    return JiraIssue(key=data["key"], self=data["self"])


def _severity_to_priority(severity: str) -> str:
    """Map our severity labels to Jira's default priority names."""
    return {
        "P1": "Highest",
        "P2": "High",
        "P3": "Medium",
        "P4": "Low",
    }.get(severity, "Medium")
