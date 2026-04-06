"""FastAPI app + routes. Glues the handlers together."""
import hashlib
import hmac
import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException, Request, Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

from .config import get_settings
from .handlers.pagerduty import handle_incident
from .models import PagerDutyIncident

logger = logging.getLogger(__name__)

# Metrics
INCIDENTS_PROCESSED = Counter(
    "incident_bot_incidents_total",
    "Incidents processed",
    ["severity", "status"],
)
WEBHOOK_LATENCY = Histogram(
    "incident_bot_webhook_seconds",
    "End-to-end webhook handling latency",
    ["endpoint"],
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logging.basicConfig(level=settings.log_level)
    logger.info("incident-response-bot starting")
    yield
    logger.info("incident-response-bot shutting down")


app = FastAPI(
    title="incident-response-bot",
    version="0.1.0",
    description="PagerDuty → Slack + Grafana + Jira incident automation",
    lifespan=lifespan,
)


def _verify_pagerduty_signature(body: bytes, header_signature: str | None) -> bool:
    """PagerDuty v3 webhook signatures are HMAC-SHA256 of the raw body."""
    if not header_signature:
        return False
    secret = get_settings().pagerduty_webhook_secret.encode()
    expected = hmac.new(secret, body, hashlib.sha256).hexdigest()
    # header is "v1=<hex>" — handle both shapes
    actual = header_signature.split("=", 1)[-1] if "=" in header_signature else header_signature
    return hmac.compare_digest(expected, actual)


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/pagerduty/incident")
async def pagerduty_incident(
    request: Request,
    x_pagerduty_signature: str | None = Header(default=None),
):
    """Main entry point. PagerDuty fires this for every incident state change."""
    body = await request.body()

    if not _verify_pagerduty_signature(body, x_pagerduty_signature):
        logger.warning("rejected webhook — invalid signature")
        raise HTTPException(status_code=401, detail="invalid signature")

    payload = json.loads(body)
    # PagerDuty v3 wraps incidents in event.data
    incident_data = payload.get("event", {}).get("data", payload)

    try:
        incident = PagerDutyIncident.model_validate(incident_data)
    except Exception as e:
        logger.exception("malformed PagerDuty payload")
        raise HTTPException(status_code=400, detail=f"malformed payload: {e}")

    with WEBHOOK_LATENCY.labels(endpoint="pagerduty").time():
        ctx = await handle_incident(incident)

    INCIDENTS_PROCESSED.labels(
        severity=incident.severity, status=incident.status
    ).inc()

    return {
        "ok": True,
        "incident_id": incident.id,
        "slack_thread_ts": ctx.slack.ts if ctx.slack else None,
        "jira_key": ctx.jira.key if ctx.jira else None,
    }


@app.post("/slack/interaction")
async def slack_interaction(request: Request):
    """Handle ack button + dropdown actions from Slack messages.

    Body is application/x-www-form-urlencoded with a single 'payload' field
    containing JSON. Signature verification happens here — see Slack docs.
    """
    # TODO: implement signature verification (X-Slack-Signature) + payload parsing
    # For brevity in this resume project, leaving the handler shell here as a hook point.
    return {"ok": True, "note": "interaction handler — implement when wiring real Slack actions"}
