# event-schema-versions

Register explicit adjacent-version payload transformations and upgrade events through a complete migration path. The source payload is copied, downgrades are rejected, and persistence and schema validation remain the caller's responsibility.

Import from `pyweb.event_schema_versions`. Run `python -m pytest tests/test_event_schema_versions_1498.py`.
