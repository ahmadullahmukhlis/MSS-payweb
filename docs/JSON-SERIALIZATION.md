# json-serialization

Opt-in APIs in `pyweb.json_serialization`.

Deterministic application JSON, not RFC 8785 canonicalization. Typed values serialize to strings and are not restored automatically. Bound untrusted input sizes.

- `json_default`
- `dumps`
- `loads`
- `canonical_json`
- `json_digest`
- `pretty_json`
- `json_clone`
- `json_equal`
- `json_lines`
- `parse_lines`
- `encode_binary`
- `decode_binary`

Run `python -m pytest -q tests/test_json_serialization.py`.
