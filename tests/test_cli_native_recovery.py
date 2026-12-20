from pathlib import Path
import pytest
from sqlalchemy.engine import make_url
from pyweb import cli_native_recovery as recovery

def target(backend="postgresql"):
    return make_url(backend+"://recovery:secret@localhost/pyweb_recovery_12345678")

@pytest.mark.parametrize("backend",["postgresql","mysql"])
def test_target(backend):
    recovery.validate_target(target(backend),make_url(backend+"://app@localhost/app"),confirmed=True)

def test_refuse_application_database():
    with pytest.raises(ValueError,match="application database"):
        recovery.validate_target(target(),target().set(host="other"),confirmed=True)

def test_confirmation():
    with pytest.raises(ValueError,match="yes-disposable"):
        recovery.validate_target(target(),make_url("sqlite:///app.db"))

def test_refuse_ordinary_database():
    with pytest.raises(ValueError,match="dedicated"):
        recovery.validate_target(target().set(database="production"),make_url("sqlite:///app.db"),confirmed=True)

def test_backend_mismatch(tmp_path,monkeypatch):
    source=tmp_path/"backup.enc"
    source.write_bytes(b"encrypted")
    (tmp_path/"backup.enc.manifest").write_bytes(b"manifest")
    workspace=tmp_path/"workspace"
    workspace.mkdir(mode=0o700)
    monkeypatch.setattr(recovery,"verify_bundle",lambda *a:{"backend":"mysql"})
    with pytest.raises(ValueError,match="backend"):
        recovery.native_recovery_drill(source,"key",workspace,target(),make_url("sqlite:///app.db"),confirmed=True)
    assert not list(workspace.iterdir())

@pytest.mark.parametrize("backend",["postgresql","mysql"])
def test_drill_pipeline(tmp_path,monkeypatch,backend):
    source=tmp_path/"backup.enc"
    source.write_bytes(b"encrypted")
    (tmp_path/"backup.enc.manifest").write_bytes(b"manifest")
    workspace=tmp_path/"workspace"
    workspace.mkdir(mode=0o700)
    monkeypatch.setattr(recovery,"verify_bundle",lambda *a:{"backend":backend})
    monkeypatch.setattr(recovery,"load_key",lambda *a:None)
    monkeypatch.setattr(recovery,"decrypt_stream",lambda src,dst,cipher:dst.write(b"dump"))
    calls=[]
    def inspect(url,*,require_empty=False):
        calls.append(require_empty)
        return {"table_count":0 if require_empty else 2,"view_count":0}
    monkeypatch.setattr(recovery,"inspect_target",inspect)
    def restore(url,path,**kwargs):
        assert Path(path).read_bytes()==b"dump"
        assert kwargs=={"confirmed":True,"empty_target":True}
    monkeypatch.setattr(recovery,"native_restore",restore)
    result=recovery.native_recovery_drill(source,"key",workspace,target(backend),make_url("sqlite:///app.db"),confirmed=True)
    assert calls==[True,False]
    assert result["native_restore_completed"]
    assert result["table_count"]==2
    assert not result["application_recovery_verified"]
    assert not list(workspace.iterdir())
