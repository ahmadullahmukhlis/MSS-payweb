from pyweb import http_allow_header as m
from types import SimpleNamespace
import pytest
routes=[SimpleNamespace(path='/a',methods={'GET'}),SimpleNamespace(path='/b',methods={'POST'})]

def test_allow_inventory_policy():
    assert m.allow_inventory_policy({'/a':['GET']})=={'/a':'GET'}

def test_allow_inventory_diff():
    assert m.allow_inventory_diff(routes,{'/a':['GET']})['unexpected']==('/b',)

def test_allow_inventory_require():
    assert m.allow_inventory_require(routes,{'/a':['GET'],'/b':['POST']})

def test_allow_inventory_digest():
    assert len(m.allow_inventory_digest({'/a':['GET']}))==64

def test_allow_route_methods():
    assert m.allow_route_methods(routes,'/a')==('GET',)

def test_allow_route_paths():
    assert m.allow_route_paths(routes,'GET')==('/a',)

def test_allow_route_method_counts():
    assert m.allow_route_method_counts(routes)=={'GET':1,'POST':1}

def test_allow_route_require_methods():
    assert m.allow_route_require_methods(routes,'/a',['GET'])==('GET',)

def test_allow_route_forbid_methods():
    assert m.allow_route_forbid_methods(routes,'/a',['DELETE'])

def test_allow_route_release_report():
    assert m.allow_route_release_report(routes,{'/a':['GET'],'/b':['POST']})['ready']
