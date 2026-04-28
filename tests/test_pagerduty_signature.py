"""Tests for the PagerDuty HMAC signature verification."""
import hashlib
import hmac

from src.incident_bot.app import _verify_pagerduty_signature
from src.incident_bot.config import get_settings


def _sign(body: bytes, secret: str) -> str:
    return "v1=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def test_valid_signature_accepted():
    body = b'{"event": {"data": {}}}'
    secret = get_settings().pagerduty_webhook_secret
    sig = _sign(body, secret)
    assert _verify_pagerduty_signature(body, sig) is True


def test_signature_without_prefix_also_accepted():
    body = b'{"x": 1}'
    secret = get_settings().pagerduty_webhook_secret
    raw_hex = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert _verify_pagerduty_signature(body, raw_hex) is True


def test_missing_signature_rejected():
    body = b'{}'
    assert _verify_pagerduty_signature(body, None) is False


def test_wrong_signature_rejected():
    body = b'{}'
    assert _verify_pagerduty_signature(body, "v1=deadbeef") is False


def test_tampered_body_rejected():
    body = b'{"event": {"data": {"id": "A"}}}'
    secret = get_settings().pagerduty_webhook_secret
    sig = _sign(body, secret)
    tampered = b'{"event": {"data": {"id": "B"}}}'
    assert _verify_pagerduty_signature(tampered, sig) is False
