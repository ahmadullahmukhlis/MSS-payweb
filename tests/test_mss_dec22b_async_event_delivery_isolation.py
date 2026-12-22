from pyweb import event_async_dispatch_policy as m
import asyncio,pytest
def run(v):return asyncio.run(v)
def fail(v):raise ValueError('no')
listeners={'a':lambda v:v+1,'b':fail}

def test_async_named_listener_inventory():
    assert len(m.async_named_listener_inventory(listeners))==2

def test_async_dispatch_isolated_named():
    assert run(m.async_dispatch_isolated_named({'a':lambda v:v},1))=={'a':1}

def test_async_named_outcome_report():
    assert run(m.async_dispatch_isolated_named(listeners,1))['a']==2

def test_async_named_failure_plan():
    assert tuple(m.async_named_failure_plan(listeners,{'a':2,'b':ValueError()}))==('b',)

def test_async_named_retry():
    assert run(m.async_named_retry({'a':lambda v:v},1,{'a':ValueError()},confirmed=True))=={'a':1}

def test_async_named_require_success():
    assert m.async_named_require_success({'a':2})=={'a':2}

def test_async_named_dispatch_required():
    assert run(m.async_named_dispatch_required({'a':lambda v:v},1))=={'a':1}

def test_async_named_success_ratio():
    assert m.async_named_success_ratio({'a':1,'b':ValueError()})==.5

def test_async_named_require_ratio():
    assert m.async_named_require_ratio({'a':1},1)=={'a':1}

def test_async_named_dispatch_report():
    assert run(m.async_named_dispatch_report(listeners,1))['failed']=={'b':'ValueError'}
