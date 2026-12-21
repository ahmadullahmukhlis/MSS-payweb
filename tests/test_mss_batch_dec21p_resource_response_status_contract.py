from pyweb.resource_responses import ResourceResponse
from pyweb.resources import Resource
import pytest,json

class R(Resource):
    @classmethod
    def item(cls,value): return {'id':value}

r=ResourceResponse(R)

def test_bad_request():
    assert r.bad_request().status_code==400

def test_unauthorized():
    assert r.unauthorized().headers['cache-control']=='no-store'

def test_forbidden():
    assert r.forbidden().status_code==403

def test_not_found():
    assert r.not_found().status_code==404

def test_conflict():
    assert r.conflict().status_code==409

def test_gone():
    assert r.gone().status_code==410

def test_unprocessable():
    assert r.unprocessable().status_code==422

def test_service_unavailable():
    assert r.service_unavailable(10).headers['retry-after']=='10'

def test_too_many_requests():
    assert r.too_many_requests(5).status_code==429

def test_reset_content():
    assert r.reset_content().status_code==205 and r.reset_content().body==b''
