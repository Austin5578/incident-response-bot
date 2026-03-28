"""Env var loading + validation via pydantic-settings."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Slack
    slack_bot_token: str
    slack_signing_secret: str
    slack_incident_channel: str

    # PagerDuty
    pagerduty_webhook_secret: str

    # Grafana
    grafana_base_url: str
    grafana_api_key: str

    # Jira
    jira_base_url: str
    jira_email: str
    jira_api_token: str
    jira_project_key: str = "OPS"

    # App
    log_level: str = "INFO"
    port: int = 8080


_settings: Settings | None = None


def get_settings() -> Settings:
    """Lazy singleton — only loads env when first called.

    Lazy because tests inject mocked settings; calling pydantic-settings
    at module import time would break tests that don't have all env vars.
    """
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
