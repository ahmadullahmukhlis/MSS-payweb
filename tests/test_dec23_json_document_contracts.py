import io
import pytest
from pyweb import json_document_admission as j

def test_json_document_contracts(tmp_path):
    raw=b'{"b":2,"a":[1]}'
    assert j.admit_json_bytes(raw)=={"a":[1],"b":2}
    assert j.admit_json_stream(io.BytesIO(raw))["b"]==2
    path=tmp_path/"data.json"; path.write_bytes(raw)
    assert j.admit_json_file(path)["a"]==[1]
    assert j.json_object_fields('{"id":1}',required=["id"],allowed=["id"])=={"id":1}
    assert j.json_array_items('[1,2]',lambda x:type(x) is int)==[1,2]
    assert j.canonical_json_document({"b":2,"a":1})=='{"a":1,"b":2}'
    assert j.json_document_digest('{"b":2,"a":1}')==j.json_document_digest('{"a":1,"b":2}')
    assert j.json_document_equal('{"x":1}','{"x":1}')
    assert not j.json_document_equal('{"x":1}','{"x":true}')
    assert j.json_document_shape(raw.decode())=={"nodes":4,"depth":3,"objects":1,"arrays":1}
    assert not j.json_document_is_valid('{"a":1,"a":2}')
    with pytest.raises(ValueError): j.admit_json_bytes(raw,max_bytes=2)
    with pytest.raises(ValueError): j.json_object_fields('{}',required=["id"])
    with pytest.raises(ValueError): j.json_array_items('[true]',lambda x:type(x) is int)
