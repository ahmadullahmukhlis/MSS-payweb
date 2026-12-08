# Event listener registration contract

Register application-owned listeners through EventContracts during startup and call require_complete before serving. Direct registrations outside this adapter are not audited. This checks registration, not successful delivery.

Run `pytest tests/test_events_listener_contract_audit.py`.
