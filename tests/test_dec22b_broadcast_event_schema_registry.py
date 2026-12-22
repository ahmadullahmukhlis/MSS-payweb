import pytest
from pyweb.broadcast_event_schema_registry import *
R={1:EventSchemas({"a":{"id":int}}),2:EventSchemas({"a":{"id":int},"b":{}})}
def test_registry():assert versioned_event_registry(R)==R
def test_validate():assert versioned_event_validate(R,1,"a",{"id":1})["version"]==1
def test_document():assert '"version":1' in versioned_event_document(R,1,"a",{"id":1})
def test_decode():assert versioned_event_decode(R,versioned_event_document(R,1,"a",{"id":1}))["payload"]=={"id":1}
def test_publish():
    with pytest.raises(PermissionError):versioned_event_publish(R,None,"c",1,"a",{"id":1},actor=None,authorize=lambda *_:True)
def test_catalog():assert versioned_event_catalog(R)[1]["a"]=={"id":"int"}
def test_changes():assert versioned_event_changes(R,1,2)["added"]==("b",)
def test_compatible():assert versioned_event_require_compatible(R,1,2)["changed"]==()
def test_latest():assert versioned_event_latest(R,"a")==2
def test_dispatch():assert versioned_event_dispatch(R,versioned_event_document(R,1,"a",{"id":1}),{(1,"a"):lambda v:v["id"]})==1
