from pyweb.validation_json_pointer_contract import *
import pytest

def test_pointer_checked():
    assert pointer_checked("/a/~1")==("a","/")

def test_pointer_detached():
    assert pointer_detached({"a":[1]},"/a")==[1]

def test_pointer_replace():
    assert pointer_replace({"a":[1]},"/a/0",2)=={"a":[2]}

def test_pointer_add():
    assert pointer_add({"a":[1]},"/a/-",2)=={"a":[1,2]}

def test_pointer_remove():
    assert pointer_remove({"a":1},"/a")=={}

def test_pointer_copy():
    assert pointer_copy({"a":1},"/a","/b")=={"a":1,"b":1}

def test_pointer_move():
    assert pointer_move({"a":1},"/a","/b")=={"b":1}

def test_pointer_test():
    assert pointer_test({"a":1},"/a",1)

def test_pointer_select():
    assert pointer_select({"a":1,"b":2},["/a"])=={"/a":1}

def test_pointer_authorized_select():
    assert pointer_authorized_select({"a":1},["/a"],actor="u",authorize=lambda *a:True)=={"/a":1}
