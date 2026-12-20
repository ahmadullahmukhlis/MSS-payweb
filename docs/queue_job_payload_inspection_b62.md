# Add bounded payload disclosure and optional explicit field projection

Default metadata-only behavior is retained. Projection is top-level only and does not automatically redact nested values. Payloads over the default inspection cap require an explicit larger budget.

Ten regression cases.

Run `pytest tests/test_queue_job_payload_inspection.py tests/test_queue_job_payload_inspection_b62.py`.
