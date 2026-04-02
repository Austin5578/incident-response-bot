"""Pydantic models for the payloads we accept + produce.

Only the fields we actually use are typed. PagerDuty's full payload is huge;
we ignore the rest.
"""
from typing import Literal
from pydantic import BaseModel, Field


class PagerDutyIncident(BaseModel):
    """Subset of PagerDuty v3 webhook payload."""

    id: str
    incident_number: int
    title: str
    description: str | None = None
    urgency: Literal["high", "low"]
    status: Literal["triggered", "acknowledged", "resolved"]
    service: dict
    html_url: str
    created_at: str

    @property
    def service_name(self) -> str:
        return self.service.get("summary", "unknown-service")

    @property
    def severity(self) -> str:
        return "P1" if self.urgency == "high" else "P3"


class JiraIssue(BaseModel):
    """Created Jira issue."""

    key: str = Field(description="Issue key like 'OPS-1234'")
    self: str = Field(description="API URL")

    @property
    def browse_url(self) -> str:
        # https://your-org.atlassian.net/rest/api/3/issue/OPS-1234 → .../browse/OPS-1234
        return self.self.split("/rest/")[0] + f"/browse/{self.key}"


class SlackMessage(BaseModel):
    """Posted Slack message handle."""

    channel: str
    ts: str = Field(description="Message timestamp, used as thread root for follow-ups")
    permalink: str | None = None


class IncidentContext(BaseModel):
    """Bundle that travels through the bot's handlers."""

    incident: PagerDutyIncident
    grafana_panel_url: str | None = None
    grafana_snapshot_url: str | None = None
    jira: JiraIssue | None = None
    slack: SlackMessage | None = None
