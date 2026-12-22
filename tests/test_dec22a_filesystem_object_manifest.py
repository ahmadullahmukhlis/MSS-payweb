import pytest
from io import BytesIO
from pyweb.filesystem_object_manifest import *
E=manifest_entry_from_bytes("a",b"abc")
def test_entry():assert manifest_stream_entry("a",BytesIO(b"abc"))==E
def test_verify():assert not manifest_verify_stream(E,BytesIO(b"abd"))
def test_digest():assert len(manifest_canonical_digest([E]))==64
def test_require_digest():
    with pytest.raises(ValueError):manifest_require_digest([E],"0"*64)
def test_authorized():
    with pytest.raises(PermissionError):manifest_authorized_plan([], [E],actor=None,authorize=lambda *_:True)
def test_budget():
    with pytest.raises(ValueError):manifest_upload_budget(manifest_transfer_plan([], [E]),max_objects=1,max_bytes=2)
def test_inventory():assert manifest_verify_inventory([E],lambda _:BytesIO(b"abc"))=={"a":True}
def test_report():assert manifest_verification_report({"a":False})["failed"]==("a",)
def test_required():
    with pytest.raises(ValueError):manifest_require_verified({"a":False})
def test_upload():
    seen=[]
    assert manifest_verified_upload(manifest_transfer_plan([], [E]),lambda _:BytesIO(b"abc"),lambda k,v:seen.append((k,v)))==(None,)
    assert seen==[("a",b"abc")]
