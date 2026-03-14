from pathlib import Path
from datetime import datetime, timezone
from src.processor import load_config, read_log_lines, process_log_file, _validate_config


class FakeSender:
    def __init__(self):
        self.sent = []
    def send(self, title: str, body: str) -> None:
        self.sent.append((title, body))


def test_process_log_file_smoke(tmp_path: Path):
    # Arrange: minimal config + log file
    cfg = tmp_path / "config.yml"
    cfg.write_text(
        """service:
  name: log-monitor
thresholds:
  window_seconds: 120
  error_count_threshold: 2
  critical_triggers_immediately: true
  scope: global
alerting:
  provider: print
logging:
  level: INFO
""",
        encoding="utf-8",
    )

    logf = tmp_path / "application.log"
    logf.write_text(
        '\n'.join([
            '{"ts":"2026-02-16T09:00:00Z","service":"svc","level":"ERROR","message":"e1"}',
            '{"ts":"2026-02-16T09:00:10Z","service":"svc","level":"ERROR","message":"e2"}',
        ]),
        encoding="utf-8",
    )

    sender = FakeSender()
    now = datetime(2026, 2, 16, 9, 0, 20, tzinfo=timezone.utc)

    # Act
    result = process_log_file(logf, cfg, sender=sender, now=now)

    # Assert
    assert result.processed_lines == 2
    assert result.parsed_entries == 2
    assert result.malformed_lines == 0
    assert result.decision.should_alert is True
    assert len(sender.sent) == 1


# --- load_config error handling ---

def test_load_config_file_not_found(tmp_path: Path):
    cfg = load_config(tmp_path / "nonexistent.yml")
    assert cfg == {}


def test_load_config_invalid_yaml(tmp_path: Path):
    bad = tmp_path / "bad.yml"
    bad.write_text(": :\n  - ]: invalid", encoding="utf-8")
    cfg = load_config(bad)
    assert cfg == {}


# --- read_log_lines error handling ---

def test_read_log_lines_file_not_found(tmp_path: Path):
    lines = read_log_lines(tmp_path / "missing.log")
    assert lines == []


def test_read_log_lines_max_lines(tmp_path: Path):
    logf = tmp_path / "big.log"
    logf.write_text("\n".join(f"line{i}" for i in range(100)), encoding="utf-8")
    lines = read_log_lines(logf, max_lines=10)
    assert len(lines) == 10


# --- _validate_config ---

def test_validate_config_missing_sections():
    assert _validate_config({"thresholds": {}}) is False


def test_validate_config_valid():
    cfg = {"thresholds": {}, "alerting": {}, "logging": {}}
    assert _validate_config(cfg) is True


# --- process_log_file with invalid config ---

def test_process_log_file_missing_config(tmp_path: Path):
    logf = tmp_path / "app.log"
    logf.write_text("", encoding="utf-8")
    result = process_log_file(logf, tmp_path / "missing.yml")
    assert result.processed_lines == 0
    assert result.decision.should_alert is False
    assert result.decision.reason == "invalid_config"
