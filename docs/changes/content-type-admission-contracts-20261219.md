# Add strict media type admission and route dependency policies

- `content_type_values`
- `parse_media_type`
- `unique_media_type`
- `validate_allowed`
- `media_status`
- `json_media_status`
- `media_rejection`
- `StrictContentType`
- `media_dependency`
- `media_report`

Run `python -m pytest -q tests/test_content_type_admission_contracts_20261219.py`. CI pending.

Opt-in restricted media grammar accepts token parameters and quoted tokens only, not arbitrary MIME syntax. Does not validate body content.
