# query-json

Opt-in APIs in `pyweb.query_json`. JSON query behavior depends on database dialect; URL helpers are not a comprehensive redirect or SSRF policy; cache helpers do not set response headers automatically.

- `json_string`: `json_string(q,'data',['name'],'a').count()==1`
- `json_integer`: `json_integer(q,'data',['n'],2).count()==1`
- `json_boolean`: `json_boolean(q,'data',['ok'],True).count()==1`
- `json_number`: `json_number(q,'data',['n'],2.0).count()==1`
- `json_string_in`: `json_string_in(q,'data',['name'],['a','b']).count()==2`
- `json_integer_between`: `json_integer_between(q,'data',['n'],1,2).count()==2`
- `json_string_like`: `json_string_like(q,'data',['name'],'a%').count()==1`
- `json_order_string`: `json_order_string(q,'data',['name'],True).first().id==2`
- `json_order_integer`: `json_order_integer(q,'data',['n'],True).first().id==2`
- `json_pluck_string`: `json_pluck_string(q.order_by('id'),'data',['name'])==['a','b']`
- `json_pluck_integer`: `json_pluck_integer(q.order_by('id'),'data',['n'])==[1,2]`
- `json_sql_null`: `json_sql_null(q,'data').count()==0`

Run `python -m pytest -q tests/test_query_json.py`.
