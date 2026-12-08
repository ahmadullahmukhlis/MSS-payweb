# Conditional local storage replacement

All writers must share the supplied lock for conditional replacement to be effective. Use a trusted storage root and an authorized path. A local threading lock is insufficient for multiple processes. The digest is a version check, not authorization.

Run `pytest tests/test_storage_object_version_condition.py`.
