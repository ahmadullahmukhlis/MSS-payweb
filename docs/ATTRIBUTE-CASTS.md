# attribute-casts

Explicit opt-in helpers in `pyweb.attribute_casts`.

- `integer`: example `integer('12') == 12`
- `unsigned`: example `unsigned('0') == 0`
- `bounded_integer`: example `bounded_integer('4',1,5) == 4`
- `fixed_decimal`: example `str(fixed_decimal('1.235')) == '1.24'`
- `calendar_date`: example `calendar_date('2025-01-02').day == 2`
- `utc_datetime`: example `utc_datetime('2025-01-01T01:00:00+01:00').hour == 0`
- `uuid_value`: example `uuid_value('00000000-0000-0000-0000-000000000001').int == 1`
- `enum_value`: example `enum_value('x',Choice) is Choice.X`
- `json_object`: example `json_object('{"x":1}') == {'x':1}`
- `json_array`: example `json_array('[1]') == [1]`
- `binary_value`: example `binary_value('YQ==') == b'a'`
- `nullable`: example `nullable(integer)(None) is None and nullable(integer)('2') == 2`

Run `python -m pytest -q tests/test_attribute_casts.py`. Tests are authored, not yet executed.
