import pytest
from starlette.responses import Response
from pyweb.http_no_store_dependency import apply_no_store,no_store

def test_cache_control():
    assert apply_no_store(Response()).headers['cache-control']=='private, no-store'

def test_pragma():
    assert apply_no_store(Response()).headers['pragma']=='no-cache'

def test_expires():
    assert apply_no_store(Response()).headers['expires'].startswith('Thu, 01 Jan 1970')

def test_overwrite():
    assert apply_no_store(Response(headers={'Cache-Control':'public'})).headers['cache-control']=='private, no-store'

def test_etag():
    assert 'etag' not in apply_no_store(Response(headers={'ETag':'abc'})).headers

def test_last_modified():
    assert 'last-modified' not in apply_no_store(Response(headers={'Last-Modified':'yesterday'})).headers

def test_retain():
    assert apply_no_store(Response(headers={'ETag':'abc'}),clear_validators=False).headers['etag']=='abc'

def test_surrogate():
    r=apply_no_store(Response(headers={'Age':'2','Surrogate-Control':'max-age=60','CDN-Cache-Control':'public'}));assert all(k not in r.headers for k in ('age','surrogate-control','cdn-cache-control'))

def test_unrelated():
    r=Response(headers={'X-Test':'1'});no_store(r);assert r.headers['x-test']=='1'

def test_invalid_policy():
    with pytest.raises(ValueError):apply_no_store(Response(),clear_validators=1)
