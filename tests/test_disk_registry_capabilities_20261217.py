import pytest
from pyweb import storage_disk_registry_provider as m
class Disk:
    def get(self,name):return name
    def put(self,name,value):return value
def registry():return m.StorageDisks({"local":Disk(),"other":object()})

def test_names():
    assert registry().names()==("local","other")

def test_has():
    assert registry().has("other")

def test_default_name():
    assert registry().default_name()=="local"

def test_with_default():
    assert registry().with_default("other").default_name()=="other"

def test_with_disk():
    assert registry().with_disk("new",Disk()).has("new")

def test_without_disk():
    assert not registry().without_disk("other").has("other")

def test_capabilities():
    assert registry().capabilities()==("get","put")

def test_supports():
    assert registry().supports("local","get","put")

def test_select_capable():
    assert registry().select_capable("get")==("local",)

def test_require_capabilities():
    with pytest.raises(ValueError):
        registry().require_capabilities("other","put")
