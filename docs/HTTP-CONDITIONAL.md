# http-conditional

Explicit opt-in helpers in `pyweb.http_conditional`.

- `strong_etag`: example `strong_etag(b'a').startswith('"')`
- `weak_etag`: example `weak_etag(b'a') == 'W/'+strong_etag(b'a')`
- `http_date`: example `http_date(STAMP) == 'Wed, 01 Jan 2025 00:00:00 GMT'`
- `parse_http_date`: example `parse_http_date('bad') is None`
- `parse_etags`: example `parse_etags('"a", W/"b"') == ('"a"','W/"b"')`
- `strong_match`: example `not strong_match('W/"a"','W/"a"')`
- `weak_match`: example `weak_match('W/"a"','"a"')`
- `if_match`: example `if_match('*','"a"') and not if_match('*',None)`
- `if_none_match`: example `not if_none_match('W/"a"','"a"')`
- `if_modified_since`: example `not if_modified_since(http_date(STAMP),STAMP)`
- `if_unmodified_since`: example `if_unmodified_since(http_date(STAMP),STAMP)`
- `conditional_status`: example `conditional_status('GET',{'If-None-Match':'"a"'},'"a"') == 304 and conditional_status('PUT',{'If-None-Match':'"a"'},'"a"') == 412`

Run `python -m pytest -q tests/test_http_conditional.py`. Tests are authored, not yet executed.
