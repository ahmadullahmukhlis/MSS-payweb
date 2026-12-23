from pyweb.json_serialization import *

def test_pointer_require_type():
    assert pointer_require_type({"a":1},"/a","number")==1

def test_pointer_replace_many():
    assert pointer_replace_many({"a":1,"b":2},{"/a":3,"/b":4})=={"a":3,"b":4}

def test_pointer_test_many():
    assert pointer_test_many({"a":1},{"/a":1})

def test_pointer_compare_exchange():
    assert pointer_compare_exchange({"a":1},"/a",1,2)=={"a":2}

def test_pointer_increment():
    assert pointer_increment({"a":1},"/a",2)=={"a":3}

def test_pointer_toggle():
    assert pointer_toggle({"a":False},"/a")=={"a":True}

def test_pointer_append():
    assert pointer_append({"a":[1]},"/a",2)=={"a":[1,2]}

def test_pointer_redact():
    assert pointer_redact({"a":1,"b":2},["/a","/missing"])=={"a":None,"b":2}

def test_pointer_type_report():
    assert pointer_type_report({"a":True})=={"":"object","/a":"boolean"}

def test_pointer_assert_paths():
    assert pointer_assert_paths({"a":1},["/a"])=={"/a":1}
