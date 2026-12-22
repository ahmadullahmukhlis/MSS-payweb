from pyweb import http_request_id_policy as m
from starlette.responses import Response
import pytest
scope={'type':'http','state':{'request_id':'abc','request_id_source':'trusted'},'headers':[]}

def test_request_id_source_value():
    assert m.request_id_source_value(scope)=='trusted'

def test_request_correlation_document():
    assert m.request_correlation_document(scope)=={'request_id':'abc','source':'trusted'}

def test_request_correlation_validate():
    assert m.request_correlation_validate(m.request_correlation_document(scope))['request_id']=='abc'

def test_request_correlation_restore():
    assert m.request_correlation_restore({},m.request_correlation_document(scope))['state']['request_id']=='abc'

def test_request_correlation_outbound():
    assert m.request_correlation_outbound(scope,{'x-request-id':'old'})=={'X-Request-ID':'abc'}

def test_request_correlation_response():
    assert m.request_correlation_response(scope,Response()).headers['X-Request-ID']=='abc'

def test_request_correlation_require():
    assert m.request_correlation_require(scope,m.request_correlation_response(scope,Response()))=='abc'

def test_request_correlation_log():
    assert m.request_correlation_log(scope,{'request_id':'bad'})['request_id']=='abc'

def test_request_correlation_inventory():
    assert len(m.request_correlation_inventory([m.request_correlation_document(scope)]))==1

def test_request_correlation_counts():
    assert m.request_correlation_counts([m.request_correlation_document(scope)])=={'trusted':1}
