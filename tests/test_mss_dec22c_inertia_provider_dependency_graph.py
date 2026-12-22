from pyweb import inertia_shared_prop_pipeline as m
import pytest
providers={'a':lambda request,props:{'id':request},'b':lambda request,props:{'name':str(props['id'])}}
deps={'a':[],'b':['a']}

def test_provider_graph_order():
    assert m.provider_graph_order(providers,deps)==('a','b')

def test_provider_graph_resolve():
    assert m.provider_graph_resolve(providers,deps,3)=={'id':3,'name':'3'}

def test_provider_graph_pipeline():
    assert m.provider_graph_pipeline(providers,deps)(3)['name']=='3'

def test_provider_graph_ancestors():
    assert m.provider_graph_ancestors(providers,deps,'b')==('a',)

def test_provider_graph_subset():
    assert tuple(m.provider_graph_subset(providers,deps,['b'])[0])==('a','b')

def test_provider_graph_resolve_subset():
    assert m.provider_graph_resolve_subset(providers,deps,['a'],3)=={'id':3}

def test_provider_graph_levels():
    assert m.provider_graph_levels(providers,deps)==(('a',),('b',))

def test_provider_graph_report():
    assert m.provider_graph_report(providers,deps)['edges']==1

def test_provider_graph_require_depth():
    assert m.provider_graph_require_depth(providers,deps,2)==('a','b')

def test_provider_graph_authorized():
    assert m.provider_graph_authorized(providers,deps,3,authorize=lambda *v:True)['id']==3

