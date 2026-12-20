import sqlite3
from contextlib import closing
import pytest
from sqlalchemy.engine import make_url
from pyweb.cli_backup_crypto import create_key
from pyweb.cli_backup_bundle import encrypted_job, verify_bundle

@pytest.fixture
def bundle(tmp_path):
    key=tmp_path/"key"
    create_key(key)
    source=tmp_path/"source.db"
    with closing(sqlite3.connect(source)) as db:
        db.execute("CREATE TABLE example (id INTEGER)")
        db.commit()
    directory=tmp_path/"backups"
    directory.mkdir(mode=0o700)
    result=encrypted_job(make_url("sqlite:///"+str(source)),directory,key)
    return directory,key,result

def test_bundle(bundle):
    directory,key,result=bundle
    assert result["authenticated"]
    assert result["database_integrity_verified"]
    assert sorted(p.name for p in directory.iterdir())==sorted([result["file"],result["manifest"]])
    report=verify_bundle(directory/result["file"],key)
    assert report["authenticated"]
    assert report["database_restore_verified"] is False

def test_tamper(bundle):
    directory,key,result=bundle
    source=directory/result["file"]
    source.write_bytes(source.read_bytes()[:-1])
    with pytest.raises(ValueError,match="checksum"):verify_bundle(source,key)

def test_manifest_tamper(bundle):
    directory,key,result=bundle
    (directory/result["manifest"]).write_bytes(b"invalid")
    with pytest.raises(ValueError,match="manifest authentication"):verify_bundle(directory/result["file"],key)

def test_wrong_key(bundle,tmp_path):
    directory,key,result=bundle
    wrong=tmp_path/"wrong"
    create_key(wrong)
    with pytest.raises(ValueError):verify_bundle(directory/result["file"],wrong)
