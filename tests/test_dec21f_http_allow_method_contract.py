from pyweb.http_allow_header import parse_allow,allows_method,require_method,with_head,with_options,allow_union,allow_intersection,allow_without,allow_difference,options_response

def test_parse_allow():
    assert parse_allow('POST, GET, GET')==('GET','POST')

def test_allows_method():
    assert allows_method('GET, HEAD','HEAD')

def test_require_method():
    assert require_method('GET','GET')=='GET'

def test_with_head():
    assert with_head(['GET'])=='GET, HEAD'

def test_with_options():
    assert with_options(['GET'])=='GET, OPTIONS'

def test_allow_union():
    assert allow_union('GET','POST, GET')=='GET, POST'

def test_allow_intersection():
    assert allow_intersection('GET, POST','POST')=='POST'

def test_allow_without():
    assert allow_without('GET, POST','POST')=='GET'

def test_allow_difference():
    assert allow_difference('GET','POST')=={'added':('POST',),'removed':('GET',)}

def test_options_response():
    assert options_response(['GET']).headers['allow']=='GET, HEAD, OPTIONS'
