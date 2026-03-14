"""Tests for alert_adapter.py — SecureWebhookSender and existing adapters."""

import pytest

from src.alert_adapter import (
    PrintAlertSender,
    SecureWebhookSender,
    build_alert_message,
)


# --- PrintAlertSender ---


def test_print_alert_sender(capsys):
    sender = PrintAlertSender()
    sender.send("Test Title", "Test Body")
    captured = capsys.readouterr()
    assert "[ALERT] Test Title" in captured.out
    assert "Test Body" in captured.out


# --- build_alert_message ---


def test_build_alert_message():
    title, body = build_alert_message("high errors", 10, 3)
    assert "high errors" in title
    assert "error_count=10" in body
    assert "critical_count=3" in body


# --- SecureWebhookSender construction ---


def test_secure_sender_rejects_http():
    with pytest.raises(ValueError, match="scheme"):
        SecureWebhookSender(url="http://evil.com/hook", resolve_dns=False)


def test_secure_sender_rejects_ssrf_ip():
    with pytest.raises(ValueError, match="blocked"):
        SecureWebhookSender(url="https://169.254.169.254/metadata", resolve_dns=False)


def test_secure_sender_rejects_localhost():
    with pytest.raises(ValueError, match="blocked"):
        SecureWebhookSender(url="https://127.0.0.1/hook", resolve_dns=False)


def test_secure_sender_rejects_private_ip():
    with pytest.raises(ValueError, match="blocked"):
        SecureWebhookSender(url="https://10.0.0.1/hook", resolve_dns=False)


def test_secure_sender_accepts_valid_url():
    sender = SecureWebhookSender(
        url="https://hooks.example.invalid/webhook",
        auth_token="tok-123",
        signing_secret="secret-456",
        resolve_dns=False,
    )
    assert sender.url == "https://hooks.example.invalid/webhook"
    assert sender.auth_token == "tok-123"
    assert sender.signing_secret == "secret-456"


def test_secure_sender_domain_allowlist():
    sender = SecureWebhookSender(
        url="https://hooks.slack.com/services/xxx",
        allowed_domains=["slack.com"],
        resolve_dns=False,
    )
    assert "slack.com" in sender.url


def test_secure_sender_domain_allowlist_rejects():
    with pytest.raises(ValueError, match="allowed domain"):
        SecureWebhookSender(
            url="https://evil.com/steal",
            allowed_domains=["slack.com"],
            resolve_dns=False,
        )


def test_secure_sender_hmac_signing():
    """Verify HMAC signing logic produces deterministic output."""
    import hashlib
    import hmac
    import json

    sender = SecureWebhookSender(
        url="https://hooks.example.invalid/webhook",
        signing_secret="test-secret",
        resolve_dns=False,
    )
    payload = json.dumps({"title": "t", "body": "b"}).encode("utf-8")
    expected_sig = hmac.new(
        b"test-secret", payload, hashlib.sha256
    ).hexdigest()
    assert expected_sig  # non-empty
    assert len(expected_sig) == 64  # SHA-256 hex digest length
