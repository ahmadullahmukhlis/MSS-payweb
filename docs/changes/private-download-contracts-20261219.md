# Add authorized private attachment metadata and bounded downloads

- `validate_filename`
- `download_filename`
- `attachment_header`
- `authorize_download`
- `private_headers`
- `read_private`
- `private_snapshot_response`
- `download_metadata`
- `private_head_response`
- `assert_private_download`

Test: `python -m pytest -q tests/test_private_download_contracts_20261219.py`. CI pending.

Route must authenticate actor. HEAD helper reads the snapshot and is for HEAD routes only. Bound concurrent memory separately.
