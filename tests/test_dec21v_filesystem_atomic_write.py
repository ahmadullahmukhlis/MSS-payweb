import hashlib
import pytest
from pyweb import filesystem_atomic_write as a
def test_chunks(tmp_path):
    p=tmp_path/"x";assert a.atomic_write_chunks(p,[b"a",b"b"])==2 and p.read_bytes()==b"ab"
def test_verified(tmp_path):
    p=tmp_path/"x";p.write_bytes(b"old")
    with pytest.raises(ValueError): a.atomic_write_verified(p,b"x","0"*64)
    assert p.read_bytes()==b"old"
def test_digest(tmp_path): assert a.atomic_write_digest(tmp_path/"x",b"x")["sha256"]==hashlib.sha256(b"x").hexdigest()
def test_create(tmp_path):
    p=tmp_path/"x";a.atomic_create(p,b"x")
    with pytest.raises(FileExistsError): a.atomic_create(p,b"y")
    assert p.read_bytes()==b"x"
def test_durable(tmp_path): assert a.atomic_write_durable(tmp_path/"x",b"x")==1
def test_text(tmp_path): assert a.atomic_write_text(tmp_path/"x","é")==2
def test_json(tmp_path):
    p=tmp_path/"x";a.atomic_write_json(p,{"x":1});assert p.read_text()=='{"x":1}'
def test_copy(tmp_path):
    p=tmp_path/"x";p.write_bytes(b"abc");assert a.atomic_copy_file(p,tmp_path/"y",chunk_size=1)==3
def test_under(tmp_path): assert a.atomic_write_under(tmp_path,"x",b"x")==1
def test_create_json(tmp_path): assert a.atomic_create_json(tmp_path/"x",{})==2
