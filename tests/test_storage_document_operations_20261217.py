import pytest
from pyweb import storage_atomic_json_document as m
from io import BytesIO
class MemoryStorage:
    def __init__(self): self.values={}
    def put_stream(self,name,chunks,*,max_bytes):
        value=b"".join(chunks)
        if len(value)>max_bytes: raise ValueError("Budget")
        self.values[name]=value
    def open_read(self,name): return BytesIO(self.values[name])

def docs():
    return m.JsonDocuments(MemoryStorage())

def test_task_1():
    """Read strict JSON rejecting duplicate keys."""
    d=docs()
    d.storage.values["x"]=b'{"x":1,"x":2}'
    with pytest.raises(ValueError):
        d.get_strict("x")

def test_task_2():
    """Write only object documents."""
    d=docs()
    with pytest.raises(ValueError):
        d.put_object("x",[])

def test_task_3():
    """Read only object documents."""
    d=docs()
    d.put("x",[])
    with pytest.raises(ValueError):
        d.get_object("x")

def test_task_4():
    """Write only array documents."""
    d=docs()
    d.put_array("x",[1])
    assert d.get("x")==[1]

def test_task_5():
    """Read strict array documents."""
    d=docs()
    d.put("x",[1])
    assert d.get_array("x")==[1]

def test_task_6():
    """Project selected JSON fields."""
    d=docs()
    d.put("x",{"a":1,"b":2})
    assert d.select_fields("x",["b"])=={"b":2}

def test_task_7():
    """Require declared document fields."""
    d=docs()
    d.put("x",{"a":1})
    with pytest.raises(ValueError):
        d.require_fields("x",["b"])

def test_task_8():
    """Copy validated JSON document."""
    d=docs()
    d.put("x",{"a":1})
    d.copy_document("x","y")
    assert d.get("y")=={"a":1}

def test_task_9():
    """Compute canonical document digest."""
    d=docs()
    d.put("x",{"a":1})
    assert len(d.document_digest("x"))==64

def test_task_10():
    """Compare stored and expected JSON semantically."""
    d=docs()
    d.put("x",{"a":1,"b":2})
    assert d.document_matches("x",{"b":2,"a":1})
