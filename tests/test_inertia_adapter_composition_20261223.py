import pytest
from starlette.requests import Request
from pyweb.inertia import Inertia

def req(headers=(),method='GET'):
    return Request({'type':'http','method':method,'path':'/home','headers':[(k.lower().encode(),v.encode()) for k,v in headers],'query_string':b'','scheme':'https','server':('example.com',443)})

def test_with_version():
    assert Inertia().with_version('2').version=='2'

def test_with_asset():
    assert Inertia().with_asset('/new.js').asset_url=='/new.js'

def test_with_history_encryption():
    assert Inertia().with_history_encryption().encrypt_history

def test_with_renderer():
    assert Inertia().with_renderer(None).ssr is None

def test_with_shared():
    a=Inertia(shared=lambda r:{'a':1}).with_shared(lambda r:{'b':2})
    assert a.shared(req())=={'a':1,'b':2}

def test_is_inertia_request():
    assert Inertia().is_inertia_request(req([('x-inertia','true')]))

def test_version_matches():
    assert not Inertia(version='2').version_matches(req([('x-inertia-version','1')]))

def test_partial_selection():
    a=Inertia()
    r=req([('x-inertia','true'),('x-inertia-partial-component','Home'),('x-inertia-partial-data','a,b')])
    assert a.partial_selection(r,'Home')['x-inertia-partial-data']==('a','b')

def test_render_validation():
    assert Inertia().render_validation(req(),'Home',{'name':'Required'}).status_code==422

def test_render_logout():
    import json
    response=Inertia().render_logout(req([('x-inertia','true')]),'Home')
    assert json.loads(response.body)['clearHistory'] is True
