import pytest
from starlette.responses import Response
from pyweb.http_response_vary_policy import vary

def test_new():
    r=Response();assert vary(r,'Accept') is r and r.headers['vary']=='Accept'

def test_case():
    r=Response(headers={'Vary':'Accept'});vary(r,'accept');assert r.headers['vary']=='Accept'

def test_multiple_lines():
    r=Response();r.headers.append('Vary','Accept');r.headers.append('Vary','Origin');vary(r,'Accept-Encoding');assert r.headers.getlist('vary')==['Accept, Origin, Accept-Encoding']

def test_wildcard():
    r=Response(headers={'Vary':'*'});vary(r,'Origin');assert r.headers['vary']=='*'

def test_wildcard_multiple():
    r=Response();r.headers.append('Vary','Accept');r.headers.append('Vary','*');vary(r,'Origin');assert r.headers.getlist('vary')==['*']

def test_dedup_existing():
    r=Response(headers={'Vary':'Accept, accept'});vary(r);assert r.headers['vary']=='Accept'

def test_empty():
    r=Response();vary(r);assert 'vary' not in r.headers

def test_invalid_new():
    with pytest.raises(ValueError):vary(Response(),'bad field')

def test_invalid_existing():
    with pytest.raises(ValueError):vary(Response(headers={'Vary':'bad field'}),'Accept')

def test_budget():
    with pytest.raises(ValueError):vary(Response(),*['X-'+str(i) for i in range(129)])
