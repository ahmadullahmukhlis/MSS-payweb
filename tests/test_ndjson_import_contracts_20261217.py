import pytest
from pyweb import storage_ndjson_import_validation as m
from io import BytesIO
class Disk:
    def __init__(self,data):self.data=data
    def open_read(self,name):return BytesIO(self.data)

def test_validate_limits():
    with pytest.raises(ValueError):
        m.validate_limits(True,10,10)

def test_decode_record():
    with pytest.raises(ValueError):
        m.decode_record(b'{"a":1,"a":2}')

def test_strict_records():
    assert list(m.strict_records(Disk(b'{"a":1}\n'),"x"))==[{"a":1}]

def test_collect_records():
    assert m.collect_records(Disk(b""),"x")==[]

def test_require_fields():
    with pytest.raises(ValueError):
        m.require_fields({},["a"])

def test_allow_fields():
    with pytest.raises(ValueError):
        m.allow_fields({"a":1},[])

def test_contract_records():
    assert list(m.contract_records(Disk(b'{"a":1}\n'),"x",required=["a"],allowed=["a"]))==[{"a":1}]

def test_record_field_counts():
    assert m.record_field_counts([{"a":1},{"a":2,"b":3}])=={"a":2,"b":1}

def test_unique_records():
    with pytest.raises(ValueError):
        list(m.unique_records(Disk(b'{"id":"a"}\n{"id":"a"}\n'),"x",key="id"))

def test_import_report():
    assert m.import_report(Disk(b'{"a":1}\n'),"x")=={"count":1,"fields":{"a":1}}
