# text-normalization

Opt-in APIs in `pyweb.text_normalization`. Numeric validation rejects binary floats; text normalization can change meaning and must not be used blindly for identifiers; retry policy does not establish operation idempotency.

- `nfc`
- `nfkc`
- `casefold_text`
- `collapse_whitespace`
- `normalize_newlines`
- `strip_marks`
- `strip_controls`
- `decimal_digits`
- `words`
- `word_count`
- `utf8_length`
- `truncate_utf8`

Run `python -m pytest -q tests/test_text_normalization.py`.
