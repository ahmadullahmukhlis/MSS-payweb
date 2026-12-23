import io
import hashlib
import pytest
from cryptography.fernet import Fernet
from pyweb.cli_backup_stream import *
from pyweb.cli_backup_crypto import create_key,load_key

def encrypted(data,cipher):
    stream=io.BytesIO();encrypt_stream(io.BytesIO(data),stream,cipher);return stream.getvalue()

@pytest.fixture
def files(tmp_path):
    key=tmp_path/"key";create_key(key);source=tmp_path/"backup";source.write_bytes(encrypted(b"abc",load_key(key)));return source,key

def test_budget():
    assert stream_budget(0)==0
    with pytest.raises(ValueError): stream_budget(True)
def test_verify():
    c=Fernet(Fernet.generate_key())
    assert verify_encrypted_stream(io.BytesIO(encrypted(b"abc",c)),c)["bytes"]==3
def test_verify_file(files):
    assert verify_encrypted_file(*files)["sha256"]==hashlib.sha256(b"abc").hexdigest()
def test_digest():
    with pytest.raises(ValueError): require_backup_digest({"sha256":"a"*64},"b"*64)
def test_file_digest(files):
    assert verify_backup_file_digest(*files,hashlib.sha256(b"abc").hexdigest())["bytes"]==3
def test_encrypt_budget():
    c=Fernet(Fernet.generate_key())
    with pytest.raises(ValueError): encrypt_stream_bounded(io.BytesIO(b"abc"),io.BytesIO(),c,maximum=2)
def test_decrypt_budget():
    c=Fernet(Fernet.generate_key());out=io.BytesIO()
    with pytest.raises(ValueError): decrypt_stream_bounded(io.BytesIO(encrypted(b"abc",c)),out,c,maximum=2)
    assert out.getvalue()==b""
def test_truncated():
    c=Fernet(Fernet.generate_key());out=io.BytesIO()
    with pytest.raises(ValueError): decrypt_stream_bounded(io.BytesIO(encrypted(b"abc",c)[:-1]),out,c)
    assert out.getvalue()==b""
def test_format(files):
    assert backup_stream_format(files[0])
def test_restore(files,tmp_path):
    out=tmp_path/"restore"
    assert backup_stream_restore(files[0],out,files[1])["bytes"]==3
    assert out.read_bytes()==b"abc"
    with pytest.raises(FileExistsError): backup_stream_restore(files[0],out,files[1])
def test_matches(files):
    assert backup_stream_matches(*files,hashlib.sha256(b"abc").hexdigest())
