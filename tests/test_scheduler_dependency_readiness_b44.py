import pytest
from pyweb.scheduler_dependency_readiness import guarded_task
def fail(): raise RuntimeError('dependency')

def test_ready():
    assert guarded_task(lambda:1,[lambda:True])()==1

def test_empty_checks():
    assert guarded_task(lambda:1,[])()==1

def test_skip():
    assert guarded_task(lambda:pytest.fail('task'),[lambda:False])() is None

def test_strict_boolean():
    assert guarded_task(lambda:pytest.fail('task'),[lambda:1])() is None

def test_short_circuit():
    assert guarded_task(lambda:pytest.fail('task'),[lambda:False,lambda:pytest.fail('check')])() is None

def test_skip_callback():
    calls=[];guarded_task(lambda:None,[lambda:False],on_skip=lambda:calls.append(1))()
    assert calls==[1]

def test_legacy_error():
    with pytest.raises(RuntimeError): guarded_task(lambda:1,[fail])()

def test_fail_closed():
    assert guarded_task(lambda:pytest.fail('task'),[fail],fail_closed=True)() is None

def test_invalid_callback():
    with pytest.raises(TypeError): guarded_task(lambda:1,[],on_skip=1)

def test_check_budget():
    with pytest.raises(ValueError): guarded_task(lambda:1,[lambda:True]*3,maximum=2)
