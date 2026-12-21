import pytest
from pyweb import filesystem_object_manifest as m
A=m.ManifestEntry("a",1,"a"*64); B=m.ManifestEntry("b",2,"b"*64)
def test_index():
    assert m.manifest_index([A])=={"a":A}
    with pytest.raises(ValueError): m.manifest_index([A,A])
def test_bytes(): assert m.manifest_bytes([A,B])==3
def test_docs(): assert m.manifest_documents([A])==({"key":"a","size":1,"digest":"a"*64},)
def test_load(): assert m.manifest_from_documents(m.manifest_documents([A]))==(A,)
def test_select(): assert m.manifest_select([A,B],["b"])==(B,)
def test_merge(): assert m.manifest_merge([A],[B])==(A,B)
def test_require():
    with pytest.raises(ValueError): m.manifest_require([A],["b"])
def test_plan(): assert m.manifest_transfer_plan([A],[B])=={"upload":(B,),"delete":("a",),"upload_bytes":2}
def test_verify(): assert not m.manifest_verify_bytes(A,b"a")
def test_entry(): assert m.manifest_verify_bytes(m.manifest_entry_from_bytes("x",b"abc"),b"abc")
