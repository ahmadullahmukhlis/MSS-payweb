# Schema-validated queue payload contracts

JobContract registers a typed handler with the existing Queue and validates payloads before dispatch and again at consumption. Use a Pydantic model with extra=forbid where appropriate. This does not version schemas automatically; retain compatibility with pending jobs.

Run `pytest tests/test_queue_payload_contracts.py`.
