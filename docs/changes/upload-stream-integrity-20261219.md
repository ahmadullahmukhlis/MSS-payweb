# Add bounded chunk admission and verified upload manifests

- `validate_digest`
- `validate_upload_limits`
- `bounded_chunks`
- `chunk_manifest`
- `require_manifest_digest`
- `verified_chunks`
- `put_checked`
- `put_authorized`
- `put_exact`
- `verify_upload`

Test: `python -m pytest -q tests/test_upload_stream_integrity_20261219.py`. CI pending.

Backend must consume the entire iterator before committing and roll back on failure. Digests are not authentication.
