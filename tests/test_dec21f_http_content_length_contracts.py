from pyweb.http_content_length_policy import require_content_length,content_length_header,body_length_matches,require_body_length,validate_framing,declared_length,body_size_header,length_remaining,verify_body_chunks,collect_body

def test_require_content_length():
    assert require_content_length(['10'])==10

def test_content_length_header():
    assert content_length_header(0)=='0'

def test_body_length_matches():
    assert body_length_matches(['2'],b'ab')

def test_require_body_length():
    assert require_body_length(['2'],b'ab')==b'ab'

def test_validate_framing():
    assert validate_framing([],['chunked'])=={'length':None,'chunked':True}

def test_declared_length():
    assert declared_length([(b'content-length',b'5')])==5

def test_body_size_header():
    assert body_size_header(b'abc')=='3'

def test_length_remaining():
    assert length_remaining(10,4)==6

def test_verify_body_chunks():
    assert list(verify_body_chunks([b'a',b'b'],declared=2))==[b'a',b'b']

def test_collect_body():
    assert collect_body([b'a'],declared=1)==b'a'
