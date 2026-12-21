from pyweb.http_range_suffix import require_range,range_header,suffix_header,content_range_header,unsatisfied_header,range_length,range_plan,range_bytes,parse_content_range,validate_range_response

def test_require_range():
    assert require_range('bytes=-2',5)==(3,4)

def test_range_header():
    assert range_header(2,4)=='bytes=2-4'

def test_suffix_header():
    assert suffix_header(3)=='bytes=-3'

def test_content_range_header():
    assert content_range_header(0,1,4)=='bytes 0-1/4'

def test_unsatisfied_header():
    assert unsatisfied_header(4)=='bytes */4'

def test_range_length():
    assert range_length('bytes=1-',4)==3

def test_range_plan():
    assert range_plan('bytes=-2',5)['length']==2

def test_range_bytes():
    assert range_bytes(b'abc','bytes=-1')==b'c'

def test_parse_content_range():
    assert parse_content_range('bytes 1-2/5')==(1,2,5)

def test_validate_range_response():
    assert validate_range_response('bytes 0-1/3',b'ab')==b'ab'
