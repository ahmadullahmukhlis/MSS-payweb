import pytest
from pyweb import testing_storage_failure_adapter as m
class Disk:
    def get(self,name):return name
    def put(self,name,data):return data
def fault():return m.FailingStorage(Disk(),operations=["get"])

def test_supported_operations():
    assert "open_read" in m.FailingStorage.supported_operations()

def test_failing_operations():
    assert fault().failing_operations()==("get",)

def test_fails_on():
    assert fault().fails_on("get")

def test_with_failures():
    assert fault().with_failures(["put"]).fails_on("put")

def test_without_failures():
    assert fault().without_failures(["get"]).get("x")=="x"

def test_healthy():
    assert fault().healthy().failing_operations()==()

def test_replace_failures():
    f=fault();f.replace_failures(["put"]);assert f.get("x")=="x"

def test_temporary_failures():
    f=fault()
    with f.temporary_failures([]):assert f.get("x")=="x"
    assert f.fails_on("get")

def test_assert_failure():
    assert fault().assert_failure("get","x")

def test_assert_available():
    assert fault().assert_available("put")
