# url-components

Opt-in APIs in `pyweb.url_components`. JSON query behavior depends on database dialect; URL helpers are not a comprehensive redirect or SSRF policy; cache helpers do not set response headers automatically.

- `query_pairs`: `query_pairs('/x?a=1&a=2')==[('a','1'),('a','2')]`
- `query_values`: `query_values('/x?a=1&a=2','a')==['1','2']`
- `append_query`: `append_query('/x?a=1',a=2)=='/x?a=1&a=2'`
- `replace_query`: `replace_query('/x?a=1',a=2)=='/x?a=2'`
- `remove_query`: `remove_query('/x?a=1&b=2','a')=='/x?b=2'`
- `without_fragment`: `without_fragment('/x#y')=='/x'`
- `with_fragment`: `with_fragment('/x','a b')=='/x#a%20b'`
- `encode_segment`: `encode_segment('a/b')=='a%2Fb'`
- `decode_segment`: `decode_segment('a%2Fb')=='a/b'`
- `origin`: `origin('https://example.com:443/a')=='https://example.com'`
- `same_origin`: `same_origin('https://example.com/a','https://example.com/b')`
- `relative_target`: `relative_target('/a?b=2')=='/a?b=2'`

Run `python -m pytest -q tests/test_url_components.py`.
