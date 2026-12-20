import pytest
from datetime import datetime,timezone
from fastapi import FastAPI,APIRouter
from fastapi.testclient import TestClient
from pyweb.api_versioned_routers import VersionedAPI,sunset_header
def setup():
    app=FastAPI();router=APIRouter()
    @router.get('/items')
    def items():return {'ok':True}
    return app,router,VersionedAPI(app)
D=datetime(2027,1,1,tzinfo=timezone.utc)

def test_route():
    a,r,v=setup();v.include(1,r);assert TestClient(a).get('/api/v1/items').status_code==200

def test_duplicate():
    a,r,v=setup();v.include(1,r)
    with pytest.raises(ValueError):v.include(1,r)

def test_sunset():
    a,r,v=setup();v.include(1,r,sunset=D);assert sunset_header(a,'/api/v1/items')=={'Sunset':'Fri, 01 Jan 2027 00:00:00 GMT'}

def test_boundary():
    a,r,v=setup();v.include(1,r,sunset=D);assert sunset_header(a,'/api/v10')=={}

def test_specific():
    a,r,v=setup();a.state.api_sunsets={'/api':'a','/api/v1':'b'};assert sunset_header(a,'/api/v1/items')=={'Sunset':'b'}

def test_missing():
    a,r,v=setup();assert sunset_header(a,'/api/v1')=={}

def test_naive():
    a,r,v=setup()
    with pytest.raises(ValueError):v.include(1,r,sunset=datetime(2027,1,1))
    assert v.versions==set()

def test_invalid_router():
    a,r,v=setup()
    with pytest.raises(TypeError):v.include(1,None)

def test_bad_prefix():
    with pytest.raises(ValueError):VersionedAPI(FastAPI(),prefix='/api//x')

def test_boolean_version():
    a,r,v=setup()
    with pytest.raises(ValueError):v.include(True,r)
