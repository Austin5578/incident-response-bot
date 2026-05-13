# Architecture

## High-level

```mermaid
flowchart TB
    subgraph external[External]
        PD[PagerDuty]
        Graf[Grafana]
        Jira
        Slack
    end

    subgraph bot[incident-response-bot]
        EP[FastAPI /pagerduty/incident]
        PDH[handlers/pagerduty.py]
        GH[integrations/grafana.py]
        JH[integrations/jira.py]
        SH[integrations/slack.py]
    end

    PD -->|webhook| EP
    EP --> PDH
    PDH -->|fetch panel| GH
    PDH -->|create ticket| JH
    PDH -->|post message| SH
    GH --> Graf
    JH --> Jira
    SH --> Slack

    Slack -.->|user clicks ack| EP2[FastAPI /slack/interaction]
    EP2 -.->|update| PD
    EP2 -.->|comment| Jira
```

## Sequence (happy path)

```mermaid
sequenceDiagram
    participant PD as PagerDuty
    participant Bot as incident-response-bot
    participant Graf as Grafana
    participant Jira
    participant Slack

    PD->>Bot: POST /pagerduty/incident<br/>+ HMAC signature
    Bot->>Bot: verify signature
    Bot->>Graf: GET /api/search?tag=service
    Graf-->>Bot: dashboard uid
    Bot->>Graf: GET /render/d-solo/UID (snapshot PNG)
    par Parallel API calls
        Bot->>Jira: POST /rest/api/3/issue
        Jira-->>Bot: issue key (OPS-1234)
    and
        Bot->>Slack: chat.postMessage
        Slack-->>Bot: ts (thread root)
    end
    Bot-->>PD: 200 OK
```

## Failure modes + behavior

| Failure | Bot behavior |
|---|---|
| PagerDuty signature invalid | 401, no further processing |
| Grafana unreachable | Log warning, continue without snapshot/panel link |
| Jira API error | Log warning, post Slack message without ticket link |
| Slack API error | 500 returned to PagerDuty (PD will retry per their policy) |
| Malformed payload | 400, no processing |

Logic in `handlers/pagerduty.py:handle_incident()`.

## Why "best-effort" steps but Slack is required

Sleep-deprived on-call engineers need the Slack message to land. Without that, they don't know there's an incident. Grafana + Jira are enrichments — losing them is annoying but recoverable. Slack failure means the bot must be loud (return 5xx so PagerDuty retries).

## Scaling shape

This service is stateless per-request. To scale: run N replicas behind a load balancer, ensure each replica has access to the same `.env` (use a secret manager — Vault, AWS Secrets Manager, sealed-secrets). No coordination needed between replicas.

Each replica handles ~10 req/sec comfortably given the async I/O. For 100 req/sec, run 10 replicas — incident frequency is rarely the bottleneck, so this scales linearly far beyond typical needs.

## Observability self-reference

The bot exposes its own `/metrics` endpoint so you can monitor THIS service in Grafana too. Key metrics:

- `incident_bot_incidents_total{severity, status}` — counter
- `incident_bot_webhook_seconds_bucket{endpoint}` — latency histogram

If alerting on incidents-not-arriving-as-expected, set up a Prometheus rule on the counter going stale.
