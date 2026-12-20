import io
import pytest
from pyweb.cli_backup_crypto import create_key, load_key
from pyweb.cli_backup_stream import transform_stream, encrypt_stream, decrypt_stream, CHUNK, MAGIC

def test_multichunk(tmp_path):
    key=tmp_path/"key"
    create_key(key)
    source=tmp_path/"source"
    source.write_bytes(b"a"*CHUNK+b"b"*CHUNK+b"end")
    encrypted=tmp_path/"encrypted"
    restored=tmp_path/"restored"
    transform_stream(source,encrypted,key)
    transform_stream(encrypted,restored,key,decrypt=True)
    assert source.read_bytes()==restored.read_bytes()
    assert restored.stat().st_mode & 0o077==0

def test_truncation_no_publication(tmp_path):
    key=tmp_path/"key"
    create_key(key)
    source=tmp_path/"source"
    source.write_bytes(b"example")
    encrypted=tmp_path/"encrypted"
    restored=tmp_path/"restored"
    transform_stream(source,encrypted,key)
    encrypted.write_bytes(encrypted.read_bytes()[:-1])
    with pytest.raises(ValueError):
        transform_stream(encrypted,restored,key,decrypt=True)
    assert not restored.exists()
    assert not list(tmp_path.glob(".pyweb-backup-*"))

def test_empty_and_trailing(tmp_path):
    key=tmp_path/"key"
    create_key(key)
    cipher=load_key(key)
    output=io.BytesIO()
    encrypt_stream(io.BytesIO(b""),output,cipher)
    decrypt_stream(io.BytesIO(output.getvalue()),io.BytesIO(),cipher)
    with pytest.raises(ValueError):
        decrypt_stream(io.BytesIO(output.getvalue()+b"x"),io.BytesIO(),cipher)

def test_existing_destination(tmp_path):
    key=tmp_path/"key"
    create_key(key)
    source=tmp_path/"source"
    source.write_bytes(b"original")
    with pytest.raises(FileExistsError):
        transform_stream(source,source,key)
    assert source.read_bytes()==b"original"

def test_wrong_key(tmp_path):
    key=tmp_path/"key"
    wrong=tmp_path/"wrong"
    create_key(key)
    create_key(wrong)
    output=io.BytesIO()
    encrypt_stream(io.BytesIO(b"example"),output,load_key(key))
    with pytest.raises(ValueError):
        decrypt_stream(io.BytesIO(output.getvalue()),io.BytesIO(),load_key(wrong))
