import sqlite3
from contextlib import closing
import pytest
from sqlalchemy.engine import make_url
from pyweb.cli_backup_crypto import create_key
from pyweb.cli_backup_bundle import encrypted_job
from pyweb.cli_recovery_drill import recovery_drill

@pytest.fixture
def bundle(tmp_path):
    key=tmp_path/"key"
    create_key(key)
    source=tmp_path/"source.db"
    with closing(sqlite3.connect(source)) as db:
        db.execute("CREATE TABLE example (id INTEGER PRIMARY KEY)")
        db.execute("INSERT INTO example VALUES (1)")
        db.commit()
    directory=tmp_path/"backups"
    directory.mkdir(mode=0o700)
    workspace=tmp_path/"workspace"
    workspace.mkdir(mode=0o700)
    result=encrypted_job(make_url("sqlite:///"+str(source)),directory,key)
    return directory/result["file"],key,workspace

def test_recovery(bundle):
    source,key,workspace=bundle
    before=source.read_bytes()
    result=recovery_drill(source,key,workspace)
    assert result["passed"]
    assert result["restore_integrity_verified"]
    assert result["table_count"]==1
    assert not result["application_recovery_verified"]
    assert source.read_bytes()==before
    assert not list(workspace.iterdir())

def test_corrupt(bundle):
    source,key,workspace=bundle
    source.write_bytes(source.read_bytes()[:-1])
    with pytest.raises(ValueError):recovery_drill(source,key,workspace)
    assert not list(workspace.iterdir())

def test_private_workspace(bundle):
    source,key,workspace=bundle
    workspace.chmod(0o755)
    with pytest.raises(ValueError,match="private"):recovery_drill(source,key,workspace)
