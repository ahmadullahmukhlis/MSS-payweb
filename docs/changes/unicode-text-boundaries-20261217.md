# Add Unicode text inspection and byte-budget operations

Runtime operations:
- `is_normalized`
- `unicode_categories`
- `has_bidi_controls`
- `strip_bidi_controls`
- `require_utf8_budget`
- `split_utf8`
- `line_count`
- `nonblank_lines`
- `normalized_equal`
- `byte_offsets`

Run `python -m pytest -q tests/test_unicode_text_boundaries_20261217.py`. CI pending.
