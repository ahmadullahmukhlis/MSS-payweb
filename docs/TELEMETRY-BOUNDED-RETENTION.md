# Bounded telemetry retention service

Pass an explicitly approved telemetry model and its timestamp column; preview a bounded batch before confirming deletion. Never use this service on security audit records or business tables without an independent retention policy. The service does not automatically install a scheduler or select diagnostic models.

Run `pytest tests/test_telemetry_bounded_retention.py`.
