# Log Behavior Analysis — service.log (Module 5)

## Source
`logs/service.log` — simulated production run output from the Log Monitoring Service.

## Observed Timeline

| Time | Level | Event | Observation |
|------|-------|-------|------------|
| 10:00:00 | INFO | Service starting: log-monitoring-service (env=dev) | Clean startup with environment label |
| 10:00:00 | INFO | Loading configuration from config/config.yml | Config load logged — good observability |
| 10:00:00 | INFO | Threshold rule loaded: 3+ ERROR within 120s (scope=per_service) | Threshold params visible in startup log |
| 10:00:00 | INFO | Critical immediate alert enabled: True | Secondary rule confirmed |
| 10:00:00 | INFO | Alert provider configured: webhook | Provider type logged |
| 10:00:00 | INFO | Monitoring log file: logs/application.log | Input file path logged |
| 10:00:01 | INFO | Processing started | Processing phase begins |
| 10:00:01 | INFO | Parsed: auth-service INFO | Normal entry |
| 10:00:01 | INFO | Parsed: auth-service ERROR | Error entry counted |
| 10:00:01 | WARNING | Skipped malformed log entry at line 4 | **Defensive behavior working** — malformed line skipped, not crashed |
| 10:00:01 | INFO | Parsed: payment-service ERROR | Error 1/3 for payment-service |
| 10:00:02 | INFO | Parsed: payment-service ERROR | Error 2/3 |
| 10:00:02 | INFO | Parsed: payment-service ERROR | Error 3/3 |
| 10:00:02 | INFO | Evaluating threshold for service=payment-service | Per-service evaluation triggered |
| 10:00:02 | INFO | Threshold met: 3 errors within 120s (service=payment-service) | **Threshold correctly triggered** |
| 10:00:02 | INFO | Attempting alert dispatch via webhook | Alert send attempted |
| 10:00:02 | ERROR | Alert dispatch failed: Connection timeout | **Alert failure** — webhook unreachable |
| 10:00:02 | WARNING | Alert failure logged — continuing processing (fail_open=True) | **fail_open working** — processing continues despite alert failure |
| 10:00:03 | INFO | Parsed: auth-service CRITICAL | Critical entry detected |
| 10:00:03 | INFO | Immediate CRITICAL detected — triggering alert | **Critical immediate rule working** |
| 10:00:03 | INFO | Alert successfully dispatched | Second alert succeeded |
| 10:00:04 | INFO | Evaluating threshold for auth-service | auth-service checked separately |
| 10:00:04 | INFO | Threshold not met for auth-service | Only 1 ERROR — below threshold of 3 |
| 10:00:05 | INFO | Processing complete | Processing phase ends |
| 10:00:05 | INFO | Run summary: Total=8, Valid=7, Malformed=1, Alerts=2, Failures=1 | **Summary logged** — all counts visible |
| 10:00:05 | INFO | Service shutting down cleanly | Clean shutdown |

## Key Behavioral Findings

### 1. Defensive Behavior Confirmed
- Malformed entry at line 4 was skipped and logged (WARNING level)
- Processing continued after malformed entry — did not crash
- Alert failure did not halt processing (fail_open behavior)

### 2. Threshold Logic Working (as simulated)
- payment-service: 3 ERROR entries in window → threshold met → alert triggered
- auth-service: 1 ERROR entry → threshold not met → no alert
- CRITICAL entry triggered immediate alert regardless of count

### 3. Alert Resilience
- First alert failed (Connection timeout) — logged at ERROR level
- fail_open=True caused processing to continue
- Second alert (CRITICAL immediate) succeeded
- Both outcomes clearly visible in logs

### 4. Observability Quality
- Startup logs show config values (threshold rules, alert provider, input file)
- Each parsed entry logged with service and level
- Threshold evaluation decisions logged per-service
- Run summary provides at-a-glance operational health
- Clean shutdown logged

### 5. Gaps Between service.log and Code
- service.log shows behaviors (malformed skip, threshold eval, alert retry) that would require a `main()` orchestrator — Module 5 `processor.py` has no `main()` function
- service.log is likely a **mock output** representing expected behavior, not actual program output
- The run summary format doesn't match any code in processor.py's `ProcessingSummary.as_dict()`
