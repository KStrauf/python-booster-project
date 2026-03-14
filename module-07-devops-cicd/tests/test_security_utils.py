import logging
import os
from unittest.mock import patch

import pytest

from src.security_utils import (
    redact_secrets,
    require_env,
    safe_config_summary,
    validate_webhook_url,
    check_file_permissions,
    RedactingFormatter,
)


# --- redact_secrets ---

def test_redact_api_key():
    text = "api_key: my-secret-123"
    result = redact_secrets(text)
    assert "my-secret-123" not in result
    assert "[REDACTED]" in result


def test_redact_token():
    text = "token = bearer_abc"
    result = redact_secrets(text)
    assert "bearer_abc" not in result
    assert "[REDACTED]" in result


def test_redact_password():
    text = "password: hunter2"
    result = redact_secrets(text)
    assert "hunter2" not in result
    assert "[REDACTED]" in result


def test_redact_url_query_param_token():
    text = "https://example.com/webhook?token=DEMO_TOKEN_123"
    result = redact_secrets(text)
    assert "DEMO_TOKEN_123" not in result
    assert "[REDACTED]" in result


def test_redact_url_query_param_api_key():
    text = "https://example.com/api?api_key=secret456&other=ok"
    result = redact_secrets(text)
    assert "secret456" not in result
    assert "[REDACTED]" in result


def test_redact_json_style():
    text = '"token": "my_secret_value"'
    result = redact_secrets(text)
    assert "my_secret_value" not in result
    assert "[REDACTED]" in result


def test_no_secrets_pass_through():
    text = "INFO: System started at 2026-03-01T09:00:00Z"
    result = redact_secrets(text)
    assert result == text


def test_empty_string():
    assert redact_secrets("") == ""
    assert redact_secrets(None) == ""


# --- require_env ---

def test_require_env_present():
    with patch.dict(os.environ, {"TEST_SECRET": "abc123"}):
        val = require_env("TEST_SECRET")
        assert val == "abc123"


def test_require_env_missing():
    with patch.dict(os.environ, {}, clear=True):
        try:
            require_env("MISSING_VAR")
            assert False, "Should have raised RuntimeError"
        except RuntimeError as exc:
            assert "MISSING_VAR" in str(exc)


# --- safe_config_summary ---

def test_safe_config_summary_redacts_webhook():
    cfg = {
        "service": {"name": "log-monitor"},
        "thresholds": {"window_seconds": 120},
        "alerting": {"provider": "print", "webhook_url": "https://secret.example.com/hook"},
        "logging": {"level": "INFO"},
    }
    summary = safe_config_summary(cfg)
    assert summary["alerting"]["webhook_url"] == "[REDACTED]"
    assert summary["thresholds"]["window_seconds"] == 120


def test_safe_config_summary_no_webhook():
    cfg = {
        "service": {"name": "log-monitor"},
        "thresholds": {},
        "alerting": {"provider": "print"},
        "logging": {},
    }
    summary = safe_config_summary(cfg)
    assert summary["alerting"]["webhook_url"] is None


def test_safe_config_summary_empty_config():
    summary = safe_config_summary({})
    assert summary["service"] == {}
    assert summary["thresholds"] == {}
    assert summary["alerting"]["webhook_url"] is None


# --- Coverage gap tests (GAP-1 through GAP-4) ---

def test_redact_webhook_url_pattern():
    """GAP-1: webhook_url pattern in _SECRET_PATTERNS."""
    text = "webhook_url: https://hooks.example.invalid/abcdef"
    result = redact_secrets(text)
    assert "https://hooks.example.invalid/abcdef" not in result
    assert "[REDACTED]" in result


def test_redact_url_query_param_secret():
    """GAP-4: &secret= URL query parameter."""
    text = "https://example.invalid/hook?secret=topSecretVal"
    result = redact_secrets(text)
    assert "topSecretVal" not in result
    assert "[REDACTED]" in result


def test_redact_url_query_param_password():
    """GAP-4: &password= URL query parameter."""
    text = "https://example.invalid/api?user=admin&password=hunter2"
    result = redact_secrets(text)
    assert "hunter2" not in result
    assert "[REDACTED]" in result


def test_redact_multiple_secrets_one_line():
    """Multiple secret patterns on one line."""
    text = 'api_key: abc123 token = xyz789 "password": "secret99"'
    result = redact_secrets(text)
    assert "abc123" not in result
    assert "xyz789" not in result
    assert "secret99" not in result


def test_redact_json_style_password():
    """JSON-style password pattern."""
    text = '"password": "p@ssw0rd!"'
    result = redact_secrets(text)
    assert "p@ssw0rd!" not in result
    assert "[REDACTED]" in result


def test_redact_json_api_key():
    """JSON-style api_key pattern."""
    text = '"api_key": "sk-live-1234567890"'
    result = redact_secrets(text)
    assert "sk-live-1234567890" not in result
    assert "[REDACTED]" in result


def test_require_env_empty_string():
    """GAP-3: Empty string should raise RuntimeError."""
    with patch.dict(os.environ, {"EMPTY_VAR": ""}):
        try:
            require_env("EMPTY_VAR")
            assert False, "Should have raised RuntimeError"
        except RuntimeError as exc:
            assert "EMPTY_VAR" in str(exc)


def test_safe_config_summary_non_dict():
    """GAP-2: Non-dict input should return safe defaults."""
    for bad_input in ["not a dict", 42, None, [1, 2, 3]]:
        summary = safe_config_summary(bad_input)
        assert summary["service"] == {}
        assert summary["thresholds"] == {}
        assert summary["alerting"]["webhook_url"] is None
        assert summary["logging"] == {}


def test_safe_config_summary_field_passthrough():
    """Verify provider, fail_open, timeout_seconds pass through correctly."""
    cfg = {
        "alerting": {
            "provider": "webhook",
            "fail_open": True,
            "timeout_seconds": 5,
            "webhook_url": "",
        },
        "logging": {"level": "DEBUG"},
    }
    summary = safe_config_summary(cfg)
    assert summary["alerting"]["provider"] == "webhook"
    assert summary["alerting"]["fail_open"] is True
    assert summary["alerting"]["timeout_seconds"] == 5
    assert summary["alerting"]["webhook_url"] is None  # empty string = None
    assert summary["logging"]["level"] == "DEBUG"


# --- validate_webhook_url ---


def test_validate_url_valid_https():
    url = validate_webhook_url("https://hooks.example.com/webhook", resolve_dns=False)
    assert url == "https://hooks.example.com/webhook"


def test_validate_url_rejects_http():
    with pytest.raises(ValueError, match="scheme"):
        validate_webhook_url("http://hooks.example.com/webhook", resolve_dns=False)


def test_validate_url_rejects_file_scheme():
    with pytest.raises(ValueError, match="scheme"):
        validate_webhook_url("file:///etc/passwd", resolve_dns=False)


def test_validate_url_rejects_empty():
    with pytest.raises(ValueError, match="empty"):
        validate_webhook_url("", resolve_dns=False)


def test_validate_url_rejects_no_hostname():
    with pytest.raises(ValueError, match="hostname"):
        validate_webhook_url("https://", resolve_dns=False)


def test_validate_url_domain_allowlist_pass():
    url = validate_webhook_url(
        "https://hooks.slack.com/services/xxx",
        allowed_domains=["slack.com"],
        resolve_dns=False,
    )
    assert url == "https://hooks.slack.com/services/xxx"


def test_validate_url_domain_allowlist_fail():
    with pytest.raises(ValueError, match="allowed domain"):
        validate_webhook_url(
            "https://evil.com/steal",
            allowed_domains=["slack.com"],
            resolve_dns=False,
        )


def test_validate_url_rejects_localhost_ip():
    with pytest.raises(ValueError, match="blocked"):
        validate_webhook_url("https://127.0.0.1/metadata", resolve_dns=False)


def test_validate_url_rejects_metadata_ip():
    with pytest.raises(ValueError, match="blocked"):
        validate_webhook_url("https://169.254.169.254/latest", resolve_dns=False)


def test_validate_url_rejects_private_ip():
    with pytest.raises(ValueError, match="blocked"):
        validate_webhook_url("https://10.0.0.1/internal", resolve_dns=False)


def test_validate_url_rejects_private_172():
    with pytest.raises(ValueError, match="blocked"):
        validate_webhook_url("https://172.16.0.1/internal", resolve_dns=False)


def test_validate_url_rejects_private_192():
    with pytest.raises(ValueError, match="blocked"):
        validate_webhook_url("https://192.168.1.1/hook", resolve_dns=False)


# --- RedactingFormatter ---


def test_redacting_formatter_redacts_secrets():
    fmt = RedactingFormatter()
    record = logging.LogRecord(
        name="test", level=logging.INFO, pathname="", lineno=0,
        msg="api_key: secret123abc", args=(), exc_info=None,
    )
    formatted = fmt.format(record)
    assert "secret123abc" not in formatted
    assert "[REDACTED]" in formatted


def test_redacting_formatter_passes_clean_messages():
    fmt = RedactingFormatter()
    record = logging.LogRecord(
        name="test", level=logging.INFO, pathname="", lineno=0,
        msg="Normal log message with no secrets", args=(), exc_info=None,
    )
    formatted = fmt.format(record)
    assert "Normal log message with no secrets" in formatted


# --- check_file_permissions ---


def test_check_file_permissions_normal(tmp_path):
    f = tmp_path / "config.yml"
    f.write_text("test")
    f.chmod(0o644)
    warnings = check_file_permissions(str(f))
    assert len(warnings) == 0


def test_check_file_permissions_world_writable(tmp_path):
    f = tmp_path / "config.yml"
    f.write_text("test")
    f.chmod(0o666)
    warnings = check_file_permissions(str(f))
    assert any("world-writable" in w for w in warnings)


def test_check_file_permissions_group_writable(tmp_path):
    f = tmp_path / "config.yml"
    f.write_text("test")
    f.chmod(0o664)
    warnings = check_file_permissions(str(f))
    assert any("group-writable" in w for w in warnings)


def test_check_file_permissions_nonexistent():
    warnings = check_file_permissions("/nonexistent/path/file.yml")
    assert warnings == []
