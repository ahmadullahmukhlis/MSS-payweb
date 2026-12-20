import pytest
from pyweb import scheduler_task_registration_contract as m
class Scheduler:
    def __init__(self):self.calls=[]
    def every(self,seconds,callback):self.calls.append((seconds,callback))
def registry():
    r=m.TaskRegistry(Scheduler());r.every("a",60,lambda:None);return r

def test_task_names():
    assert registry().task_names()==("a",)

def test_has_task():
    assert registry().has_task("a")

def test_interval():
    assert registry().interval("a")==60

def test_missing_tasks():
    assert registry().missing_tasks(["a","b"])==("b",)

def test_tasks_with_interval():
    assert registry().tasks_with_interval(30,60)==("a",)

def test_interval_groups():
    assert registry().interval_groups()=={60:("a",)}

def test_validate_batch():
    with pytest.raises(ValueError):
        registry().validate_batch([("a",1,lambda:None)])

def test_register_batch():
    r=registry();assert r.register_batch([("b",10,lambda:None)])==("b",) and r.interval("b")==10

def test_interval_mismatches():
    assert registry().interval_mismatches({"a":10})=={"a":{"expected":10,"actual":60}}

def test_registration_report():
    assert registry().registration_report()["count"]==1
