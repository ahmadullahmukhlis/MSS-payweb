# typed-config

Opt-in helpers in `pyweb.typed_config`.

- `required`: `required({'A':'x'},'A')=='x'`
- `text_value`: `text_value({},'A','x')=='x'`
- `bool_value`: `bool_value({'A':'false'},'A') is False`
- `int_value`: `int_value({'A':'3'},'A',minimum=1)==3`
- `decimal_value`: `str(decimal_value({'A':'1.20'},'A'))=='1.20'`
- `csv_value`: `csv_value({'A':'x, y'},'A')==('x','y')`
- `json_value`: `json_value({'A':'[1]'},'A')==[1]`
- `choice_value`: `choice_value({'A':'x'},'A',['x'])=='x'`
- `url_value`: `url_value({'A':'https://example.com'},'A')=='https://example.com'`
- `duration_seconds`: `duration_seconds({'A':'2h'},'A')==7200`
- `path_value`: `path_value({'A':'x'},'A','/tmp')==Path('/tmp/x')`
- `load_schema`: `load_schema({'A':'3'},{'a':lambda e:int_value(e,'A')})=={'a':3}`

Run `python -m pytest -q tests/test_typed_config.py`. Tests not yet executed.
