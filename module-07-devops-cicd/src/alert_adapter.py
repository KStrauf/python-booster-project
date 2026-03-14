"""alert_adapter.py

Alert adapter abstraction.

In production this might call email/SMS/webhook providers.
For the starter codebase, we keep it mockable and safe.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Optional


class AlertSender(Protocol):
    def send(self, title: str, body: str) -> None:
        ...


@dataclass
class PrintAlertSender:
    """Simple sender used for demos; prints to stdout."""
    prefix: str = "[ALERT]"

    def send(self, title: str, body: str) -> None:
        print(f"{self.prefix} {title}\n{body}")


def build_alert_message(reason: str, error_count: int, critical_count: int) -> tuple[str, str]:
    title = f"Log monitor alert: {reason}"
    body = f"error_count={error_count} critical_count={critical_count}"
    return title, body


# ---------------------------------------------------------------------------
# Secure webhook sender — remediates A07, A10, A02
# ---------------------------------------------------------------------------

import hashlib
import hmac
import json
import ssl
import urllib.request

from .security_utils import validate_webhook_url


class SecureWebhookSender:
    """Webhook sender with SSRF protection, auth headers, and HMAC signing.

    Implements the AlertSender Protocol.
    """

    def __init__(
        self,
        url: str,
        auth_token: str = "",
        signing_secret: str = "",  # nosec B107
        allowed_domains: Optional[list[str]] = None,
        timeout_seconds: int = 5,
        resolve_dns: bool = True,
    ):
        self.url = validate_webhook_url(
            url, allowed_domains=allowed_domains, resolve_dns=resolve_dns
        )
        self.auth_token = auth_token
        self.signing_secret = signing_secret
        self.timeout_seconds = timeout_seconds

    def send(self, title: str, body: str) -> None:
        payload = json.dumps({"title": title, "body": body}).encode("utf-8")

        headers: dict[str, str] = {"Content-Type": "application/json"}

        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"

        if self.signing_secret:
            sig = hmac.new(
                self.signing_secret.encode("utf-8"),
                payload,
                hashlib.sha256,
            ).hexdigest()
            headers["X-Webhook-Signature"] = f"sha256={sig}"

        req = urllib.request.Request(
            self.url, data=payload, headers=headers, method="POST"
        )

        ctx = ssl.create_default_context()
        with urllib.request.urlopen(  # nosec B310
            req, timeout=self.timeout_seconds, context=ctx
        ) as resp:
            status = getattr(resp, "status", 200)
            if status < 200 or status >= 300:
                raise RuntimeError(f"Webhook returned status {status}")
