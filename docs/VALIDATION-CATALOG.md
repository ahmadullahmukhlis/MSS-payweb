# Extended validation catalog

40 additional declarative rules integrated into Validator. Rule arguments are trusted configuration, not user input. `confirmed` requires an explicit confirmation field name. `before` and `after` use ISO dates; URL validation is syntax only, not SSRF protection. `distinct` is quadratic, so limit array size. Unknown fields are not returned.

- `accepted`
- `declined`
- `ascii`
- `alpha`
- `alpha_num`
- `alpha_dash`
- `lowercase`
- `uppercase`
- `hex_color`
- `uuid`
- `ulid`
- `ip`
- `ipv4`
- `ipv6`
- `json`
- `date`
- `url`
- `list`
- `distinct`
- `filled`
- `starts_with:ab,xy`
- `ends_with:bc,xy`
- `doesnt_start_with:ab,xy`
- `doesnt_end_with:bc,xy`
- `not_in:a,b`
- `different:other`
- `confirmed:other`
- `digits:3`
- `min_digits:2`
- `max_digits:2`
- `digits_between:2,3`
- `size:3`
- `between:2,3`
- `multiple_of:3`
- `gt:limit`
- `gte:limit`
- `lt:limit`
- `lte:limit`
- `before:2026-01-01`
- `after:2026-01-01`

Run `python -m pytest -q tests/test_validation_catalog.py`.
