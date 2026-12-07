# http-range

Opt-in helpers in `pyweb.http_range`.

- `parse_range`: `parse_range('bytes=-2',5) == ByteRange(3,4)`
- `content_range`: `content_range(ByteRange(1,2),5) == 'bytes 1-2/5'`
- `unsatisfied_range`: `unsatisfied_range(5) == 'bytes */5'`
- `range_headers`: `range_headers(ByteRange(1,2),5)['Content-Length']=='2'`
- `full_headers`: `full_headers(0)['Content-Length']=='0'`
- `slice_bytes`: `slice_bytes(b'abc',ByteRange(1,2))==b'bc'`
- `stream_range`: `list(stream_range(BytesIO(b'abcd'),ByteRange(1,3),2))==[b'bc',b'd']`
- `disposition`: `disposition('a.txt').startswith('attachment;')`
- `if_range_matches`: `not if_range_matches('W/"a"','W/"a"')`
- `range_decision`: `range_decision('bytes=9-',5)==(416,None)`
- `content_length_matches`: `content_length_matches({'Content-Length':'5'},5)`
- `head_metadata`: `head_metadata({'Trailer':'x','Content-Length':'1'})=={'Content-Length':'1'}`

Run `python -m pytest -q tests/test_http_range.py`. Tests not yet executed.
