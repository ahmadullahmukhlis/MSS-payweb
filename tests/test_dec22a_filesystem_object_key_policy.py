import pytest
from pyweb.filesystem_object_key_policy import *
def test_segments():assert object_segments("a/b")==("a","b")
def test_parent():assert object_parent("a/b")=="a" and object_parent("a") is None
def test_basename():assert object_basename("a/b")=="b"
def test_within():assert not object_within("tenant2/a","tenant")
def test_relative():
    with pytest.raises(ValueError):object_relative("other/a","tenant")
def test_namespace():
    with pytest.raises(ValueError):object_namespace("tenant","../a")
def test_inventory():assert object_scoped_inventory("tenant",["tenant/a"])=={"a":"tenant/a"}
def test_authorized():
    with pytest.raises(PermissionError):object_authorized_key("tenant","a",actor=None,authorize=lambda *_:True,action="read")
def test_operation():assert object_scoped_operation("tenant","a",lambda k:k,actor=1,authorize=lambda *_:True,action="read")=="tenant/a"
def test_move():assert object_prefix_move("a/b/c","a","d")=="d/b/c"
