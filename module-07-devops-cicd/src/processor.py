"""processor.py

Orchestrates reading log lines, parsing, threshold evaluation, and alerting.
Designed for:
  - unit testing
  - CI exercises (lint/test/security)
  - later extension with more dependencies
"""

from __future__ import annotations

import argparse
import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

import yaml

from .alert_adapter import AlertSender, PrintAlertSender, build_alert_message
from .parser import LogEntry, parse_log_line
from .security_utils import (
    safe_config_summary,
    check_file_permissions,
    RedactingFormatter,
)
from .threshold import ThresholdConfig, ThresholdDecision, evaluate_threshold


_MAX_LOG_LINES = 50_000


@dataclass
class ProcessResult:
    processed_lines: int
    parsed_entries: int
    malformed_lines: int
    decision: ThresholdDecision


def load_config(path: Path) -> dict:
    """Load YAML config from *path*. Returns ``{}`` on any file/parse error."""
    logger = logging.getLogger("log_monitor")
    try:
        with path.open("r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}
    except FileNotFoundError:
        logger.error("Config file not found: %s", path)
        return {}
    except PermissionError:
        logger.error("Permission denied reading config file: %s", path)
        return {}
    except yaml.YAMLError as exc:
        logger.error("Invalid YAML in config: %s", exc)
        return {}
    return cfg


def _validate_config(cfg: dict) -> bool:
    """Return True if *cfg* has the minimum required sections."""
    required = ("thresholds", "alerting", "logging")
    missing = [k for k in required if k not in cfg]
    if missing:
        logging.getLogger("log_monitor").error(
            "Config missing required sections: %s", missing
        )
        return False
    return True


def build_threshold_config(cfg: dict) -> ThresholdConfig:
    t = cfg.get("thresholds", {}) if isinstance(cfg, dict) else {}
    return ThresholdConfig(
        window_seconds=int(t.get("window_seconds", 120)),
        error_count_threshold=int(t.get("error_count_threshold", 3)),
        critical_triggers_immediately=bool(t.get("critical_triggers_immediately", True)),
        scope=str(t.get("scope", "global")),
    )


def read_log_lines(log_path: Path, max_lines: int = _MAX_LOG_LINES) -> List[str]:
    """Read log lines from *log_path*, returning at most *max_lines* lines."""
    logger = logging.getLogger("log_monitor")
    try:
        lines: List[str] = []
        with log_path.open("r", encoding="utf-8") as f:
            for line in f:
                lines.append(line.rstrip("\n"))
                if len(lines) >= max_lines:
                    logger.warning(
                        "Reached max_lines limit (%d), truncating", max_lines
                    )
                    break
        return lines
    except FileNotFoundError:
        logger.error("Log file not found: %s", log_path)
        return []
    except PermissionError:
        logger.error("Permission denied reading log file: %s", log_path)
        return []


def parse_entries(lines: Iterable[str]) -> Tuple[List[LogEntry], int]:
    entries: List[LogEntry] = []
    malformed = 0
    for line in lines:
        entry, reason = parse_log_line(line)
        if entry is None:
            malformed += 1
            logging.getLogger("log_monitor").warning("Malformed log line skipped: %s", reason)
            continue
        entries.append(entry)
    return entries, malformed


def _configure_logging() -> None:
    """Set up logging with secret redaction on all output."""
    logger = logging.getLogger("log_monitor")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(RedactingFormatter(
            fmt="%(asctime)s %(levelname)s %(name)s - %(message)s"
        ))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)


def process_log_file(
    log_path: Path,
    config_path: Path,
    sender: Optional[AlertSender] = None,
    *,
    now=None,
    service: Optional[str] = None,
) -> ProcessResult:
    logger = logging.getLogger("log_monitor")
    cfg = load_config(config_path)

    # A01 remediation: check file permissions on config and log files
    for fpath in [config_path, log_path]:
        for warning in check_file_permissions(str(fpath)):
            logger.warning("SECURITY: %s", warning)

    if not cfg or not _validate_config(cfg):
        decision = ThresholdDecision(
            should_alert=False, reason="invalid_config",
            error_count=0, critical_count=0,
        )
        return ProcessResult(
            processed_lines=0, parsed_entries=0,
            malformed_lines=0, decision=decision,
        )

    logger.info("Loaded config summary: %s", safe_config_summary(cfg))

    threshold_cfg = build_threshold_config(cfg)
    sender = sender or PrintAlertSender()

    lines = read_log_lines(log_path)
    entries, malformed = parse_entries(lines)
    decision = evaluate_threshold(entries, threshold_cfg, now=now, service=service)

    logger.info(
        "Processed=%d Parsed=%d Malformed=%d Decision=%s ErrorCount=%d CriticalCount=%d",
        len(lines),
        len(entries),
        malformed,
        decision.reason,
        decision.error_count,
        decision.critical_count,
    )

    if decision.should_alert:
        title, body = build_alert_message(
            decision.reason, decision.error_count, decision.critical_count
        )
        try:
            sender.send(title, body)
            logger.info("Alert sent successfully.")
        except (OSError, RuntimeError, ValueError) as e:
            logger.exception("Alert send failed: %s", e)

    return ProcessResult(
        processed_lines=len(lines),
        parsed_entries=len(entries),
        malformed_lines=malformed,
        decision=decision,
    )


def main() -> None:
    """CLI entry point for the log monitoring service."""
    _configure_logging()
    ap = argparse.ArgumentParser(description="Log Monitoring Service")
    ap.add_argument("--config", default="config/config.yml", help="Path to config YAML")
    ap.add_argument("--logfile", default="logs/application.log", help="Path to log file")
    args = ap.parse_args()

    result = process_log_file(Path(args.logfile), Path(args.config))
    print(
        f"Processed={result.processed_lines} Parsed={result.parsed_entries} "
        f"Malformed={result.malformed_lines} Alert={result.decision.should_alert}"
    )


if __name__ == "__main__":
    main()
