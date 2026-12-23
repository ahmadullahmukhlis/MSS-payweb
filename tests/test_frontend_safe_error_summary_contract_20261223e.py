import pytest
from pyweb import frontend_client_error_envelope as m
@pytest.fixture
def errors():return [{'loc':('body','secret'),'input':'private','msg':'private'},{'loc':('query','name'),'msg':'bad'}]

def test_bounded_error_inventory(errors):
    assert m.bounded_error_inventory(errors,maximum=1)['truncated']

def test_safe_validation_summary(errors):
    assert m.safe_validation_summary(errors)['source_counts']=={'body':1,'query':1}

def test_safe_summary_response(errors):
    assert b'private' not in m.safe_summary_response(errors).body

def test_validate_safe_summary(errors):
    assert m.validate_safe_summary(m.safe_validation_summary(errors))['code']=='validation_failed'

def test_safe_summary_sources(errors):
    assert m.safe_summary_sources(m.safe_validation_summary(errors))==('body','query')

def test_safe_summary_require_complete(errors):
    with pytest.raises(ValueError):m.safe_summary_require_complete(m.safe_validation_summary(errors,maximum=1))

def test_safe_summary_compare(errors):
    a=m.safe_validation_summary(errors);assert m.safe_summary_compare(a,a)=={'body':0,'query':0}

def test_install_safe_summary(errors):
    from fastapi import FastAPI
    app=FastAPI();assert m.install_safe_summary(app) is app

def test_safe_status_contract(errors):
    assert m.safe_status_contract(404,m.safe_error_response(404)).status_code==404

def test_require_safe_summary_response(errors):
    assert m.require_safe_summary_response(m.safe_summary_response(errors))['source_counts']['body']==1
