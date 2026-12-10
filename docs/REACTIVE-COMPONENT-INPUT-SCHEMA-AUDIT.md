# Reactive strict input schema registration audit

Run during startup or CI to identify registered action schemas that accept or ignore extra fields. Nested models require separate auditing.

Run `pytest tests/test_reactive_component_input_schema_audit.py`.
