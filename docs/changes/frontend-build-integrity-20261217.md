# Add bounded build artifact hashing and manifest verification

Ten operations:
- `validate_artifact_names`
- `artifact_path`
- `artifact_digest`
- `artifact_manifest`
- `manifest_size`
- `manifest_changes`
- `verify_manifest`
- `require_manifest`
- `manifest_json`
- `artifact_report`

Run `python -m pytest -q tests/test_frontend_build_integrity_20261217.py`. CI pending.

Use a trusted stable build tree. Digests do not authenticate the manifest; verification covers only named artifacts.
