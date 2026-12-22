import hashlib,stat,pytest
from pyweb.filesystem_atomic_write import *
D=hashlib.sha256(b"abc").hexdigest()
def test_verified(tmp_path):
    p=tmp_path/"f";assert atomic_stream_verified(p,[b"a",b"bc"],D)["size"]==3
def test_create(tmp_path):
    p=tmp_path/"f";p.write_bytes(b"old")
    with pytest.raises(FileExistsError):atomic_stream_create(p,[b"new"])
    assert p.read_bytes()==b"old"
def test_copy(tmp_path):
    p=tmp_path/"a";p.write_bytes(b"abc");assert atomic_copy_verified(p,tmp_path/"b",D)["sha256"]==D
def test_create_verified(tmp_path):
    p=tmp_path/"f"
    with pytest.raises(ValueError):atomic_create_verified(p,[b"x"],D)
    assert not p.exists()
def test_mode(tmp_path):
    p=tmp_path/"f";atomic_write_mode(p,b"x",mode=0o640);assert stat.S_IMODE(p.stat().st_mode)==0o640
def test_lines(tmp_path):
    p=tmp_path/"f";atomic_write_lines(p,["a","b"]);assert p.read_bytes()==b"a\nb\n"
def test_ndjson(tmp_path):
    p=tmp_path/"f";atomic_write_ndjson(p,[{"x":1}]);assert p.read_text()=='{"x":1}\n'
def test_exclusive(tmp_path):
    p=tmp_path/"a";p.write_bytes(b"x");assert atomic_copy_exclusive(p,tmp_path/"b")["size"]==1
def test_authorized(tmp_path):
    with pytest.raises(PermissionError):atomic_authorized_write(tmp_path/"f",b"x",actor=1,authorize=lambda *_:False)
def test_text(tmp_path):
    p=tmp_path/"f";assert atomic_create_text(p,"é")==2
