from pyweb.http_prefer_return import parse_return_headers,resolve_return,prefers_minimal,prefers_representation,preference_header,preference_applied,minimal_response,representation_response,preferred_response,return_decision

def test_parse_return_headers():
    assert parse_return_headers(['return=minimal'])=='minimal'

def test_resolve_return():
    assert resolve_return('')=='representation'

def test_prefers_minimal():
    assert prefers_minimal('return=minimal')

def test_prefers_representation():
    assert prefers_representation('return=representation')

def test_preference_header():
    assert preference_header('minimal')=='return=minimal'

def test_preference_applied():
    assert preference_applied(__import__('starlette.responses',fromlist=['Response']).Response(),'minimal').headers['preference-applied']=='return=minimal'

def test_minimal_response():
    assert minimal_response(status=201,location='/items/1').status_code==201

def test_representation_response():
    assert representation_response({'id':1}).status_code==200

def test_preferred_response():
    assert preferred_response('return=minimal',{'id':1}).body==b''

def test_return_decision():
    assert return_decision('')['explicit'] is False
