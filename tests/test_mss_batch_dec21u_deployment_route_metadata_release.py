from pyweb import deployment_static_route_contract as m
from fastapi import FastAPI
import pytest
app=FastAPI()
@app.get('/items',name='items')
def items(): return []
@app.post('/items',name='create',include_in_schema=False)
def create(): return {}
spec={'method':'GET','path':'/items','name':'items','in_schema':True}

def test_route_metadata_count():
    assert m.route_metadata_count(app)==2

def test_route_metadata_for_path():
    assert len(m.route_metadata_for_path(app,'/items'))==2

def test_route_metadata_methods():
    assert m.route_metadata_methods(app,'/items')==('GET','POST')

def test_route_metadata_names():
    assert m.route_metadata_names(app)==('create','items')

def test_route_hidden_metadata():
    assert m.route_hidden_metadata(app)[0]['method']=='POST'

def test_route_metadata_prefix():
    assert len(m.route_metadata_prefix(app,'/items'))==2

def test_route_metadata_digest():
    assert len(m.route_metadata_digest(app))==64

def test_route_contract_coverage():
    assert m.route_contract_coverage(app,[spec])=={'required':1,'matched':1,'ready':True}

def test_route_require_methods():
    assert m.route_require_methods(app,'/items',['GET'])==('GET','POST')

def test_route_require_digest():
    assert m.route_require_digest(app,m.route_metadata_digest(app))==m.route_metadata_digest(app)
