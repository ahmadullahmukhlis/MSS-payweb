# Add strict request media type and charset dependencies

Ten operations:
- `normalize_media_type`
- `parse_content_type`
- `content_type_from_request`
- `is_json_media_type`
- `require_strict_media_types`
- `require_json_media`
- `require_charset`
- `require_form_media`
- `require_multipart_boundary`
- `require_parameter_policy`

Run `python -m pytest -q tests/test_strict_media_type_contracts_20261217.py`. CI pending.
