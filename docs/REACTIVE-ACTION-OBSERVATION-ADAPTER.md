# Reactive action execution telemetry

Wrap registered synchronous component action handlers to observe outcomes and durations without recording user input. Metrics are best effort and do not replace durable audit logs.

Run `pytest tests/test_reactive_action_observation_adapter.py`.
