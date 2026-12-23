from pyweb.testing_storage_scripted_failures import *
import pytest
class Store:
    def get(self,key): return key
    def put(self,key,value): return value
def script(): return ScriptedStorage(Store(),{"get":[2]})
def failed_script():
    s=script();s.get("a")
    with pytest.raises(OSError): s.get("b")
    return s

def test_fail_at():
    assert script().fail_at("get",[1,3])==(1,3)

def test_fail_next_n():
    assert script().fail_next_n("get",2)==(1,2)

def test_failure_count():
    assert failed_script().failure_count("get")==1

def test_schedule_snapshot():
    assert script().schedule_snapshot()=={"get":(2,)}

def test_pending_failure_count():
    assert script().pending_failure_count()==1

def test_assert_failures_consumed():
    assert failed_script().assert_failures_consumed()

def test_assert_failure_count():
    assert failed_script().assert_failure_count("get",1)

def test_fork():
    assert script().fork().schedule_snapshot()=={"get":(2,)}

def test_reset_scenario():
    assert script().reset_scenario().pending_failure_count()==0

def test_assert_snapshot():
    assert failed_script().assert_snapshot({"get":2,"put":0})
