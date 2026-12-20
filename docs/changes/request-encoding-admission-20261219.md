# Add explicit content encoding admission and route-level identity checks

- `encoding_values`
- `parse_encoding`
- `unique_encoding`
- `identity_status`
- `identity_report`
- `encoding_rejection`
- `require_identity`
- `identity_dependency`
- `StrictIdentityEncoding`
- `install_identity_encoding`

Run `python -m pytest -q tests/test_request_encoding_admission_20261219.py`. CI pending.

Identity-only admission does not decompress data or validate request bodies. Install before body processing.
