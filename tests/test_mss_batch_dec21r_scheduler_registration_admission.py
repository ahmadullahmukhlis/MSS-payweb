from pyweb import scheduler_task_registration_contract as m
import pytest
class Scheduler:
    def __init__(self): self.rows=[]
    def every(self,seconds,callback): self.rows.append((seconds,callback))
def fn(): return None
def registry():
    r=m.TaskRegistry(Scheduler(),max_tasks=4);r.every('a',10,fn);r.every('b',20,fn);return r

def test_registry_task_count():
    assert m.registry_task_count(registry())==2

def test_registry_is_full():
    assert not m.registry_is_full(registry())

def test_registry_has_all():
    assert m.registry_has_all(registry(),['a','b'])

def test_registry_has_any():
    assert m.registry_has_any(registry(),['x','b'])

def test_registry_select():
    assert m.registry_select(registry(),['a','x'])=={'a':10}

def test_registry_interval_counts():
    assert m.registry_interval_counts(registry())=={10:1,20:1}

def test_registry_missing_plan():
    assert m.registry_missing_plan(registry(),{'a':10,'c':30})=={'c':30}

def test_registry_require_intervals():
    assert m.registry_require_intervals(registry(),{'a':10}).has_task('a')

def test_registry_plan_report():
    assert m.registry_plan_report(registry(),[('c',30,fn)])=={'names':('c',),'intervals':{'c':30},'remaining_capacity':1}

def test_registry_register_missing():
    assert m.registry_register_missing(registry(),{'a':10,'c':30},{'c':fn})==('c',)

def test_plan_capacity():
    r=registry()
    with pytest.raises(ValueError): m.registry_register_missing(r,{'c':1,'d':1,'e':1},{'c':fn,'d':fn,'e':fn})
    assert r.task_names()==('a','b')
