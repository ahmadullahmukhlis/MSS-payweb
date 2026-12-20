# Add safe download filename and disposition utilities

Ten operations:
- `validate_filename`
- `ascii_filename`
- `encoded_filename`
- `inline_disposition`
- `content_disposition`
- `normalized_filename`
- `filename_extension`
- `require_extension`
- `download_headers`
- `filename_byte_budget`

Run `python -m pytest -q tests/test_safe_download_filenames_20261217.py`. CI pending.
