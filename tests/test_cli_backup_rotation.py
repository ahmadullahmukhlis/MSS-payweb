import pytest
from pyweb.cli_backup_crypto import create_key, transform
from pyweb.cli_backup_stream import transform_stream, CHUNK
from pyweb.cli_backup_rotation import rotate_backup

@pytest.mark.parametrize("streaming",[False,True])
def test_rotation(tmp_path,streaming):
    old=tmp_path/"old.key"
    new=tmp_path/"new.key"
    create_key(old)
    create_key(new)
    source=tmp_path/"source"
    original=tmp_path/"original.enc"
    rotated=tmp_path/"rotated.enc"
    recovered=tmp_path/"recovered"
    source.write_bytes(b"a"*CHUNK+b"end")
    convert=transform_stream if streaming else transform
    convert(source,original,old)
    initial=original.read_bytes()
    assert rotate_backup(original,rotated,old,new,streaming=streaming)["source_preserved"]
    assert original.read_bytes()==initial
    with pytest.raises(ValueError):convert(rotated,recovered,old,decrypt=True)
    assert not recovered.exists()
    convert(rotated,recovered,new,decrypt=True)
    assert recovered.read_bytes()==source.read_bytes()

def test_same_key(tmp_path):
    key=tmp_path/"key"
    create_key(key)
    source=tmp_path/"source"
    source.write_bytes(b"example")
    with pytest.raises(ValueError,match="differ"):
        rotate_backup(source,tmp_path/"dest",key,key)

def test_truncated_stream(tmp_path):
    old=tmp_path/"old"
    new=tmp_path/"new"
    create_key(old)
    create_key(new)
    source=tmp_path/"source"
    source.write_bytes(b"example")
    encrypted=tmp_path/"encrypted"
    transform_stream(source,encrypted,old)
    encrypted.write_bytes(encrypted.read_bytes()[:-1])
    dest=tmp_path/"rotated"
    with pytest.raises(ValueError):
        rotate_backup(encrypted,dest,old,new,streaming=True)
    assert not dest.exists()
    assert not list(tmp_path.glob(".pyweb-rotation-*"))

def test_no_overwrite(tmp_path):
    old=tmp_path/"old"
    new=tmp_path/"new"
    create_key(old)
    create_key(new)
    source=tmp_path/"source"
    source.write_bytes(b"example")
    encrypted=tmp_path/"encrypted"
    transform(source,encrypted,old)
    before=encrypted.read_bytes()
    with pytest.raises(FileExistsError):
        rotate_backup(encrypted,encrypted,old,new)
    assert encrypted.read_bytes()==before
