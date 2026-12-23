import pytest,asyncio
from pyweb import event_async_dispatch_policy as m

def test_listener_dependencies():
    with pytest.raises(ValueError):m.listener_dependencies({'a':lambda p:1},{'a':['missing']})

def test_listener_layers():
    f=lambda p:1;assert m.listener_layers({'a':f,'b':f},{'b':['a']})==(('a',),('b',))

def test_listener_timeout_policy():
    with pytest.raises(ValueError):m.listener_timeout_policy(0)

def test_invoke_timed_listener():
    async def f(p):return p
    assert asyncio.run(m.invoke_timed_listener(f,2,1))==2

def test_dispatch_dependency_graph():
    async def bad(p):raise ValueError('private')
    async def good(p):return 1
    r=asyncio.run(m.dispatch_dependency_graph({'a':bad,'b':good},None,{'b':['a']}));assert r['b']['status']=='skipped'

def test_dependency_dispatch_summary():
    assert m.dependency_dispatch_summary({'a':{'status':'ok'}})=={'ok':1}

def test_dependency_dispatch_errors():
    assert m.dependency_dispatch_errors({'a':{'status':'failed','error_type':'ValueError'}})=={'a':'ValueError'}

def test_dependency_dispatch_values():
    assert m.dependency_dispatch_values({'a':{'status':'ok','value':2}})=={'a':2}

def test_dependency_dispatch_require():
    with pytest.raises(RuntimeError):m.dependency_dispatch_require({'a':{'status':'skipped'}})

def test_dispatch_graph_required():
    async def f(p):return p
    assert asyncio.run(m.dispatch_graph_required({'a':f},3,{}))=={'a':3}
