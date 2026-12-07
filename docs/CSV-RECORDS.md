# csv-records

Explicit opt-in helpers in `pyweb.csv_records`.

- `read_rows`: `read_rows('a,b\\n1,2')==[['a','b'],['1','2']]`
- `write_rows`: `write_rows([['a,b']])=='"a,b"\\r\\n'`
- `validate_header`: `validate_header(['a'])==('a',)`
- `read_records`: `read_records('a,b\\n1,2')==[{'a':'1','b':'2'}]`
- `write_records`: `write_records([{'a':1}],['a'])=='a\\r\\n1\\r\\n'`
- `select_columns`: `select_columns([{'a':1,'b':2}],['a'])==[{'a':1}]`
- `rename_columns`: `rename_columns([{'a':1}],{'a':'b'})==[{'b':1}]`
- `cast_columns`: `cast_columns([{'a':'1'}],{'a':int})==[{'a':1}]`
- `required_columns`: `not required_columns([{'a':1}],['b'])`
- `blank_to_none`: `blank_to_none([{'a':''}])==[{'a':None}]`
- `spreadsheet_safe`: `spreadsheet_safe('=1+1')=="'=1+1"`
- `safe_export`: `safe_export([{'a':'=1'}],['a'])=="a\\r\\n'=1\\r\\n"`

Run `python -m pytest -q tests/test_csv_records.py`. Tests not executed. Network classification is not an SSRF defense or authorization policy; CSV escaping is not a universal spreadsheet security guarantee.
