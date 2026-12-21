from pyweb import scheduler_dependency_readiness as m
import asyncio
import pytest
def broken(): raise RuntimeError('private details')
async def good(): return True
checks={'good':lambda:True,'bad':broken}

def test_dependency_check_result():
    assert m.dependency_check_result(broken) is False

def test_dependency_safe_report():
    assert m.dependency_safe_report(checks)['blocked']==('bad',)

def test_guarded_safe_task():
    assert m.guarded_safe_task(lambda:1,checks)() is None

def test_async_dependency_check():
    assert asyncio.run(m.async_dependency_check(good))

def test_async_readiness_report():
    assert asyncio.run(m.async_readiness_report({'x':good}))['ready']

def test_async_require_ready():
    assert asyncio.run(m.async_require_ready({'x':good}))['ready']

def test_async_guarded_task():
    assert asyncio.run(m.async_guarded_task(good,{'x':good})())

def test_dependency_required_subset():
    assert tuple(m.dependency_required_subset(checks,['good']))==('good',)

def test_dependency_report_changes():
    assert m.dependency_report_changes(m.dependency_safe_report(checks),m.dependency_safe_report({'good':lambda:True}))['removed']==('bad',)

def test_dependency_guard_report():
    assert not m.dependency_guard_report(lambda:1,checks)['executed']

def test_propagate_when_configured():
    with pytest.raises(RuntimeError): m.dependency_safe_report(checks,fail_closed=False)
