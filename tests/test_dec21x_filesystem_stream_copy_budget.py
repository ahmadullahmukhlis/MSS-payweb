import pytest,hashlib
from io import BytesIO
from pyweb.filesystem_stream_copy_budget import *
D=hashlib.sha256(b"abc").hexdigest()
def P():return copy_transfer_policy(expected_size=3,expected_digest=D)
def test_policy():
    with pytest.raises(ValueError):copy_transfer_policy(maximum=1,expected_size=2)
def test_validate():
    with pytest.raises(ValueError):copy_validate_transfer({"bytes_written":1,"sha256":D},P())
def test_stage():assert copy_stage(BytesIO(b"abc"),BytesIO(),P())["sha256"]==D
def test_atomic(tmp_path):
    target=tmp_path/"a";target.write_bytes(b"old")
    with pytest.raises(ValueError):copy_atomic_publish(BytesIO(b"x"),target,policy=P())
    assert target.read_bytes()==b"old"
def test_file(tmp_path):
    a=tmp_path/"a";a.write_bytes(b"abc");assert copy_verified_file(a,tmp_path/"b",policy=P())["bytes_written"]==3
def test_bytes(tmp_path):assert copy_verified_bytes(b"abc",tmp_path/"a",policy=P())["sha256"]==D
def test_only():assert copy_verify_only(BytesIO(b"abc"),P())["bytes_written"]==3
def test_under(tmp_path):assert copy_verified_under(BytesIO(b"abc"),tmp_path,"a",policy=P())["bytes_written"]==3
def test_auth(tmp_path):
    with pytest.raises(PermissionError):copy_authorized_publish(BytesIO(b"x"),tmp_path/"a",actor=None,authorize=lambda *_:True)
def test_staged():assert copy_staged_bytes(BytesIO(b"abc"),policy=P())[0]==b"abc"
