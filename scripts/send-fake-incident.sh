#!/usr/bin/env bash
# Send a fake PagerDuty webhook to the local bot for end-to-end testing.
# Usage: ./scripts/send-fake-incident.sh [url]
#
# Reads PAGERDUTY_WEBHOOK_SECRET from .env so the HMAC signature is valid.

set -euo pipefail

URL="${1:-http://localhost:8080/pagerduty/incident}"

# Load .env
if [ -f .env ]; then
    set -a
    source .env
    set +a
fi

: "${PAGERDUTY_WEBHOOK_SECRET:?PAGERDUTY_WEBHOOK_SECRET not set in .env}"

PAYLOAD=$(cat <<'JSON'
{
  "event": {
    "data": {
      "id": "PFAKE001",
      "incident_number": 9999,
      "title": "Synthetic test alert — checkout-api error rate",
      "description": "This is a fake incident for testing the bot end-to-end. Delete the resulting Slack message + Jira ticket when done.",
      "urgency": "high",
      "status": "triggered",
      "service": {"id": "PSVC1", "summary": "checkout-api"},
      "html_url": "https://example.pagerduty.com/incidents/PFAKE001",
      "created_at": "2026-05-13T10:32:00Z"
    }
  }
}
JSON
)

SIG=$(printf '%s' "$PAYLOAD" | openssl dgst -sha256 -hmac "$PAGERDUTY_WEBHOOK_SECRET" | awk '{print "v1="$2}')

echo "→ Sending fake incident to $URL"
echo "→ Signature: $SIG"
echo ""

curl -X POST "$URL" \
    -H "Content-Type: application/json" \
    -H "X-PagerDuty-Signature: $SIG" \
    -d "$PAYLOAD" \
    -w "\n\nHTTP status: %{http_code}\n"
