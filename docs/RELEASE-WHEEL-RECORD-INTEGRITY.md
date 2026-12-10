# Wheel RECORD content integrity verification

Verify a project-built wheel against SHA-256 RECORD entries without extraction. This deliberately requires SHA-256 and rejects optional signature entries unless recorded. It checks internal consistency, not authenticity or provenance.

Run `pytest tests/test_release_wheel_record_integrity.py`.
