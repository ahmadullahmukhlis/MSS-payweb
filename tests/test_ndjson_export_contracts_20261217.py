import pytest
from pyweb import storage_atomic_ndjson_export as m
class Disk:
    def put_stream(self,name,chunks,*,max_bytes):
        raw=b"".join(chunks)
        if len(raw)>max_bytes:raise ValueError("Budget exceeded")
        return raw

def test_encode_record():
    assert m.encode_record({"x":1})==b'{"x":1}\n'

def test_bounded_records():
    with pytest.raises(ValueError):
        list(m.bounded_records([{"a":1}],max_line=2))

def test_encode_records():
    assert m.encode_records([{"a":1}])==b'{"a":1}\n'

def test_record_size():
    assert m.record_size({"a":1})==8

def test_export_manifest():
    assert m.export_manifest([{"a":1}])["bytes"]==8

def test_export_checked():
    assert m.export_checked(Disk(),"x",[{"a":1}])==b'{"a":1}\n'

def test_project_records():
    assert list(m.project_records([{"a":1,"b":2}],["a"]))==[{"a":1}]

def test_export_projection():
    assert m.export_projection(Disk(),"x",[{"a":1,"b":2}],["b"])==b'{"b":2}\n'

def test_verify_manifest():
    assert m.verify_manifest([{"a":1}],m.export_manifest([{"a":1}]))

def test_export_with_manifest():
    assert m.export_with_manifest(Disk(),"x",[{"a":1}])["manifest"]==m.export_manifest([{"a":1}])
