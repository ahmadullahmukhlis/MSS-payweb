from types import SimpleNamespace
import pytest
from sqlalchemy.engine import make_url
from pyweb import cli_native_backup as backup

@pytest.mark.parametrize("backend,tool,variable",[("postgresql","pg_dump","PGPASSWORD"),("mysql","mysqldump","MYSQL_PWD")])
def test_native_arguments(monkeypatch,backend,tool,variable):
    monkeypatch.setattr(backup.shutil,"which",lambda name:"/bin/"+name)
    args,env=backup.native_command(make_url(backend+"://user:secret@localhost/example"),"backup")
    assert args[0]=="/bin/"+tool
    assert "secret" not in " ".join(args)
    assert env[variable]=="secret"

def test_backup(monkeypatch,tmp_path):
    monkeypatch.setattr(backup.shutil,"which",lambda name:name)
    def execute(args,**kwargs):
        kwargs["stdout"].write(b"dump")
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(backup.subprocess,"run",execute)
    url=make_url("postgresql://user:secret@localhost/example")
    path=tmp_path/"backup.dump"
    assert backup.native_backup(url,path)["verified"] is False
    assert path.read_bytes()==b"dump"
    with pytest.raises(FileExistsError):backup.native_backup(url,path)

def test_failure_cleanup(monkeypatch,tmp_path):
    monkeypatch.setattr(backup.shutil,"which",lambda name:name)
    monkeypatch.setattr(backup.subprocess,"run",lambda *a,**k:SimpleNamespace(returncode=1))
    path=tmp_path/"failed.dump"
    with pytest.raises(ValueError):backup.native_backup(make_url("mysql://user:secret@localhost/example"),path)
    assert not path.exists()

def test_restore_confirmation():
    with pytest.raises(ValueError,match="--empty-target"):
        backup.native_restore(make_url("mysql://user@localhost/example"),"missing.sql",confirmed=True)

def test_query_rejected():
    with pytest.raises(ValueError,match="query"):
        backup.native_command(make_url("postgresql://user@localhost/example?sslmode=require"),"backup")
