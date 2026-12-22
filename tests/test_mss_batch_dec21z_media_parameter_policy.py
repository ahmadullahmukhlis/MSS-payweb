import pytest
from pyweb import http_media_type_validation as m
v='application/json; charset=utf-8'

def test_media_parameter_policy():
    assert m.media_parameter_policy(v,required=['charset'])=={'charset':'utf-8'}

def test_media_require_parameter():
    assert m.media_require_parameter(v,'charset','utf-8')=='utf-8'

def test_media_canonical_header():
    assert m.media_canonical_header(v)=='application/json; charset="utf-8"'

def test_media_exact_match():
    assert m.media_exact_match(v,'APPLICATION/JSON; charset="utf-8"')

def test_media_require_exact():
    assert m.media_require_exact(v,v)==m.media_canonical_header(v)

def test_media_require_json_parameters():
    assert m.media_require_json_parameters(v)=='application/json'

def test_media_require_multipart_parameters():
    assert m.media_require_multipart_parameters('multipart/form-data; boundary=abc')=='abc'

def test_media_parameter_dependency():
    assert callable(m.media_parameter_dependency(['application/json']))

def test_media_parameter_difference():
    assert m.media_parameter_difference(v,'application/json')['removed']=={'charset':'utf-8'}

def test_media_json_body_contract():
    assert m.media_json_body_contract(v,b'{"a":1}')=={'a':1}

def test_unknown_parameter():
    with pytest.raises(ValueError): m.media_require_json_parameters('application/json; x=1')
