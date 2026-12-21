from pyweb.http_response_stream_budget import coalesce_chunks,nonempty_chunks,require_digest,collect_verified,write_chunks,read_chunks,text_chunks,ndjson_chunks,slice_chunks,stream_response

def test_coalesce_chunks():
    assert list(coalesce_chunks([b'a',b'bcd'],chunk_size=2,max_bytes=4))==[b'ab',b'cd']

def test_nonempty_chunks():
    assert list(nonempty_chunks([b'',b'a'],max_bytes=1))==[b'a']

def test_require_digest():
    assert list(require_digest([b'a'],__import__('hashlib').sha256(b'a').hexdigest(),max_bytes=1))==[b'a']

def test_collect_verified():
    assert collect_verified([b'a'],__import__('hashlib').sha256(b'a').hexdigest(),max_bytes=1)==b'a'

def test_write_chunks():
    assert write_chunks(__import__('io').BytesIO(),[b'ab'],max_bytes=2)==2

def test_read_chunks():
    assert list(read_chunks(__import__('io').BytesIO(b'abc'),chunk_size=2,max_bytes=3))==[b'ab',b'c']

def test_text_chunks():
    assert list(text_chunks(['é'],max_bytes=2))==[b'\xc3\xa9']

def test_ndjson_chunks():
    assert list(ndjson_chunks([1],max_bytes=2))==[b'1\n']

def test_slice_chunks():
    assert b''.join(slice_chunks([b'ab',b'cd'],1,3,max_bytes=4))==b'bc'

def test_stream_response():
    assert stream_response([b'a'],max_bytes=1).media_type=='application/octet-stream'
