# incident-response-bot

> A small FastAPI service that turns PagerDuty alerts into actionable Slack threads. Enriches alerts with Grafana panel snapshots, auto-creates a Jira ticket, and gives on-call engineers a single place to coordinate during an incident.

[![Tests](https://github.com/Austin5578/incident-response-bot/actions/workflows/test.yml/badge.svg)](https://github.com/Austin5578/incident-response-bot/actions/workflows/test.yml)
[![Container Build](https://github.com/Austin5578/incident-response-bot/actions/workflows/build.yml/badge.svg)](https://github.com/Austin5578/incident-response-bot/actions/workflows/build.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## What this is

I built this after the third 3-AM page where I had to: copy the alert into Slack, manually find the relevant Grafana dashboard, screenshot it, open Jira, create a ticket, paste a thread link. Five minutes of toil per page, repeated for every incident, while the system is on fire.

This service does all five of those things automatically the moment a PagerDuty webhook lands.

## Flow

```mermaid
sequenceDiagram
    participant PD as PagerDuty
    participant Bot as incident-response-bot
    participant Graf as Grafana
    participant Jira
    participant Slack

    PD->>Bot: webhook POST /pagerduty/incident
    Bot->>Bot: validate signature
    Bot->>Graf: fetch panel snapshot URL<br/>(matched by service tag)
    Graf-->>Bot: rendered PNG + perma-link
    Bot->>Jira: create incident ticket<br/>(severity, service, link)
    Jira-->>Bot: ticket key (e.g. OPS-1234)
    Bot->>Slack: post threaded message<br/>(alert + graph + ticket + ack button)
    Slack-->>Bot: thread_ts (for follow-ups)
    Bot->>PD: ack webhook (200)
```

The on-call engineer wakes up to a Slack message that already has:
- The alert details (severity, service, what fired)
- A Grafana panel showing the metric that triggered the alert
- A pre-filled Jira ticket they can edit later
- An ack button that updates PagerDuty + the Jira ticket in one click

## Running it

### Local dev

```bash
cp .env.example .env
# fill in Slack bot token, PagerDuty webhook secret, Grafana API key, Jira creds
docker compose up
# Bot listens on http://localhost:8080
```

### Test locally with a fake PagerDuty webhook

```bash
./scripts/send-fake-incident.sh
# Posts a sample payload to http://localhost:8080/pagerduty/incident
# Check #incidents in your Slack workspace
```

### Production

```bash
docker build -t incident-response-bot:latest .
# Push to your registry, deploy to K8s / ECS / wherever
# Set the webhook URL in PagerDuty: https://your-bot.example.com/pagerduty/incident
```

## Configuration

All config via env vars. See `.env.example` for the full list. Key ones:

| Var | What |
|---|---|
| `SLACK_BOT_TOKEN` | `xoxb-...` bot token, needs `chat:write` + `chat:write.public` |
| `SLACK_INCIDENT_CHANNEL` | Channel ID where incident threads land (e.g. `C01234`) |
| `PAGERDUTY_WEBHOOK_SECRET` | Shared secret for HMAC signature validation |
| `GRAFANA_BASE_URL` | e.g. `https://grafana.example.com` |
| `GRAFANA_API_KEY` | Service account token with `Viewer` role |
| `JIRA_BASE_URL` | e.g. `https://your-org.atlassian.net` |
| `JIRA_EMAIL` + `JIRA_API_TOKEN` | Auth |
| `JIRA_PROJECT_KEY` | e.g. `OPS` — incidents land in this project |

## Endpoints

| Endpoint | Auth | What |
|---|---|---|
| `POST /pagerduty/incident` | PagerDuty HMAC | Main webhook — drives the flow above |
| `POST /slack/interaction` | Slack signed-secret | Handles ack button + dropdown actions |
| `GET /healthz` | none | Liveness/readiness probe |
| `GET /metrics` | none | Prometheus scrape endpoint |

## Project shape

```
src/incident_bot/
├── app.py                 # FastAPI app + routes
├── config.py              # env var loading + validation
├── models.py              # Pydantic models for PD/Slack/Jira payloads
├── handlers/
│   ├── pagerduty.py       # parse + dispatch incoming webhooks
│   └── grafana.py         # match alert → dashboard panel
└── integrations/
    ├── slack.py           # send threaded messages, handle interactions
    ├── jira.py            # create + update tickets
    └── grafana.py         # render panel snapshots via /render API
```

## Why FastAPI (not Flask)

See [docs/ADR-001-fastapi-over-flask.md](docs/ADR-001-fastapi-over-flask.md). Short version: async I/O matters here because the bot makes ~5 outbound API calls per webhook, and serialization matters because PagerDuty's payload schema is deep.

## Limitations & honest caveats

- **No PagerDuty replay protection.** The HMAC check verifies authenticity but a replayed webhook would re-fire the flow. For production, add a nonce or timestamp check (~10 lines, in `handlers/pagerduty.py`).
- **Single Slack workspace.** Multi-workspace requires re-architecting the auth layer.
- **No incident timeline tracking.** The bot fires-and-forgets; correlating subsequent webhooks (escalations, resolutions) to the original thread is a v2 feature.
- **Grafana panel matching is by tag.** If your alerts and dashboards aren't tagged consistently with `service`, the bot falls back to a generic "system health" panel.

## License

MIT — see [LICENSE](LICENSE).
