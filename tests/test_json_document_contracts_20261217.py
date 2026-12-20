import pytest
from pyweb import json_serialization as m

def test_task_1():
    """Reject duplicate keys in strict JSON."""
    with pytest.raises(ValueError):
        m.strict_loads('{"x":1,"x":2}')

def test_task_2():
    """Load only object documents."""
    assert m.load_object('{"x":1}')=={"x":1}

def test_task_3():
    """Load only array documents."""
    with pytest.raises(ValueError):
        m.load_array('{}')

def test_task_4():
    """Escape pointer tokens."""
    assert m.pointer_escape("a~/b")=="a~0~1b"

def test_task_5():
    """Decode pointer tokens."""
    assert m.pointer_tokens("/a~1b/~0")==("a/b","~")

def test_task_6():
    """Resolve nested pointers."""
    assert m.pointer_get({"x":[3]},"/x/0")==3

def test_task_7():
    """Detect missing pointers."""
    assert not m.pointer_exists({"x":[]},"/x/0")

def test_task_8():
    """Apply JSON merge patches without mutating input."""
    a={"x":{"y":1},"z":2}
    assert m.merge_patch(a,{"x":{"a":3},"z":None})=={"x":{"y":1,"a":3}}
    assert a["z"]==2

def test_task_9():
    """Enforce NDJSON record budget."""
    with pytest.raises(ValueError):
        m.strict_lines("1\n2",max_records=1)

def test_task_10():
    """Measure encoded UTF-8 payload size."""
    assert m.encoded_json_size("é")==4
