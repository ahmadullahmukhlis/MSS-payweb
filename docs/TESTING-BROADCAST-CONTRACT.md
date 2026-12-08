# Transactional broadcast test contract

Use with a disposable BroadcastBus database to assert emitted events and cursor boundaries. The positive assertion inspects at most 100 rows. This does not simulate authorized WebSocket delivery or external subscribers.

Run `pytest tests/test_testing_broadcast_contract.py`.
