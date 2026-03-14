"""security_utils.py

Small helpers for security-aware scripting (Module 7).
Demonstrates:
  - secret redaction before logging
  - failing fast on required environment variables
  - safe config summaries (do not log secrets)
"""

from __future__ import annotations

import ipaddress
import logging
import os
import re
import socket
import stat
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


_SECRET_PATTERNS = [
    re.compile(r"(api[_-]?key)\s*[:=]\s*([^\s]+)", re.IGNORECASE),
    re.compile(r"(token)\s*[:=]\s*([^\s]+)", re.IGNORECASE),
    re.compile(r"(password)\s*[:=]\s*([^\s]+)", re.IGNORECASE),
    re.compile(r"(webhook_url)\s*[:=]\s*([^\s]+)", re.IGNORECASE),
    # URL query-parameter secrets: ?token=xxx or &api_key=xxx
    re.compile(r"([?&](token|api_key|password|secret)=)([^&\s]+)", re.IGNORECASE),
    # JSON-style secrets: "token": "value"
    re.compile(r'("(?:api[_-]?key|token|password|secret)"\s*:\s*")([^"]+)(")', re.IGNORECASE),
]


def redact_secrets(text: str) -> str:
    redacted = text or ""
    for i, pat in enumerate(_SECRET_PATTERNS):
        if i == len(_SECRET_PATTERNS) - 2:
            # URL query-param pattern: preserve key=, redact value
            redacted = pat.sub(r"\1[REDACTED]", redacted)
        elif i == len(_SECRET_PATTERNS) - 1:
            # JSON-style pattern: preserve key and quotes, redact value
            redacted = pat.sub(r"\1[REDACTED]\3", redacted)
        else:
            redacted = pat.sub(r"\1=[REDACTED]", redacted)
    return redacted


def require_env(name: str) -> str:
    val = os.getenv(name)
    if not val:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return val


def safe_config_summary(cfg: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(cfg, dict):
        cfg = {}
    alerting = cfg.get("alerting", {})
    return {
        "service": cfg.get("service", {}),
        "thresholds": cfg.get("thresholds", {}),
        "alerting": {
            "provider": alerting.get("provider"),
            "fail_open": alerting.get("fail_open"),
            "timeout_seconds": alerting.get("timeout_seconds"),
            "webhook_url": "[REDACTED]" if alerting.get("webhook_url") else None,
        },
        "logging": cfg.get("logging", {}),
    }


# ---------------------------------------------------------------------------
# SSRF Protection — URL validation (remediates A10, A01, A02, A07)
# ---------------------------------------------------------------------------

_ALLOWED_SCHEMES = frozenset({"https"})

_BLOCKED_IP_RANGES = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fd00::/8"),
]


def validate_webhook_url(
    url: str,
    allowed_domains: Optional[List[str]] = None,
    resolve_dns: bool = True,
) -> str:
    """Validate a webhook URL against SSRF protections.

    Checks:
      1. Scheme must be https
      2. Hostname must be present
      3. IP literals must not be in private/reserved ranges
      4. If allowed_domains is provided, hostname must match
      5. Resolved IPs must not be in blocked ranges (if resolve_dns=True)

    Returns the validated URL string.
    Raises ValueError on any check failure.
    """
    if not url or not url.strip():
        raise ValueError("Webhook URL is empty")

    url = url.strip()
    parsed = urlparse(url)

    if parsed.scheme not in _ALLOWED_SCHEMES:
        raise ValueError(
            f"URL scheme '{parsed.scheme}' is not allowed. "
            f"Permitted: {sorted(_ALLOWED_SCHEMES)}"
        )

    hostname = parsed.hostname
    if not hostname:
        raise ValueError("URL has no hostname")

    # Block IP literals in private/reserved ranges
    try:
        ip = ipaddress.ip_address(hostname)
    except ValueError:
        ip = None

    if ip is not None:
        for blocked in _BLOCKED_IP_RANGES:
            if ip in blocked:
                raise ValueError(
                    f"IP address {ip} is in blocked range {blocked}"
                )

    if allowed_domains is not None:
        matched = any(
            hostname == d or hostname.endswith(f".{d}")
            for d in allowed_domains
        )
        if not matched:
            raise ValueError(
                f"Hostname '{hostname}' is not in the allowed domain list"
            )

    if resolve_dns and ip is None:
        try:
            addr_infos = socket.getaddrinfo(hostname, None)
            for _fam, _typ, _proto, _canon, sockaddr in addr_infos:
                resolved_ip = ipaddress.ip_address(sockaddr[0])
                for blocked in _BLOCKED_IP_RANGES:
                    if resolved_ip in blocked:
                        raise ValueError(
                            f"Hostname '{hostname}' resolves to blocked IP "
                            f"{resolved_ip} in range {blocked}"
                        )
        except socket.gaierror:
            pass  # DNS failure OK for placeholder URLs like example.invalid

    return url


def check_file_permissions(path: str) -> List[str]:
    """Check file permissions and return a list of security warnings."""
    warnings: List[str] = []
    try:
        st = os.stat(path)
        mode = st.st_mode
        if mode & stat.S_IWOTH:
            warnings.append(
                f"File '{path}' is world-writable (mode {oct(mode)})"
            )
        if mode & stat.S_IWGRP:
            warnings.append(
                f"File '{path}' is group-writable (mode {oct(mode)})"
            )
    except OSError:
        pass
    return warnings


class RedactingFormatter(logging.Formatter):
    """Logging formatter that applies redact_secrets() to all output."""

    def format(self, record: logging.LogRecord) -> str:
        original = super().format(record)
        return redact_secrets(original)
