import pytest
from pyweb import http as h

def test_problem_response():
    assert h.problem_response(400,'Bad request').media_type=='application/problem+json'

def test_not_modified():
    assert h.not_modified(etag='"abc"').status_code==304

def test_service_unavailable():
    assert h.service_unavailable(10).headers['retry-after']=='10'

def test_too_many_requests():
    assert h.too_many_requests(10).status_code==429

def test_local_redirect():
    assert h.local_redirect('/home').headers['location']=='/home'

def test_private_json():
    assert h.private_json({'x':1}).headers['cache-control']=='private, no-store'

def test_public_json():
    assert h.public_json({},max_age=5).headers['cache-control']=='public, max-age=5'

def test_json_attachment():
    assert h.json_attachment({},'report.json').headers['content-disposition']=='attachment; filename="report.json"'

def test_method_not_allowed():
    assert h.method_not_allowed(['GET','HEAD']).headers['allow']=='GET, HEAD'

def test_reset_content():
    assert h.reset_content().status_code==205 and h.reset_content().body==b''
