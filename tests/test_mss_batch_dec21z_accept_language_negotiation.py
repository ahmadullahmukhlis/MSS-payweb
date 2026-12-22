from pyweb import http_accept_language_parser as m
import pytest
supported=['en','en-US','ps','fa-AF']

def test_language_range_inventory():
    assert m.language_range_inventory('ps;q=0,en;q=0.75')=={'ps':0,'en':750}

def test_supported_languages():
    assert m.supported_languages(supported)==tuple(supported)

def test_language_quality():
    assert m.language_quality('en;q=0.5,en-us;q=0','en-US')==0

def test_rank_languages():
    assert m.rank_languages('ps;q=1,en;q=0.8',supported)==('ps','en','en-US')

def test_select_language():
    assert m.select_language('ps,en;q=0.5',supported)=='ps'

def test_language_header():
    assert m.language_header(['ps','en'])=='ps, en'

def test_language_from_headers():
    assert m.language_from_headers(['ps','en;q=0.5'])=='ps,en;q=0.5'

def test_language_decision():
    assert m.language_decision('en;q=0,*;q=1',supported)['excluded']==('en','en-US')

def test_language_response():
    assert _response().headers['Content-Language']=='ps'

def test_language_dependency():
    assert callable(m.language_dependency(supported))

def _response():
    from starlette.responses import Response
    return m.language_response(Response(),'ps')

def test_excluded_wildcard():
    assert m.select_language('*;q=0',supported,default='en') is None

def test_duplicate_range():
    with pytest.raises(ValueError): m.language_range_inventory('en,EN;q=0')
