# Authorized queue job metadata inspection

Inspect individual job metadata through trusted operator authorization. Payload disclosure is opt-in and requires a policy that authorizes sensitive data access. Never expose this as a public queue endpoint.

Run `pytest tests/test_queue_job_payload_inspection.py`.
