from pathlib import Path
import pytest
from pyweb.upgrade_backups import create_backup,complete_backup,restore_backup

def test_restore_backend_preview_and_apply(tmp_path):
    main=tmp_path/"main.py"
    main.write_text("value=2\n")
    snapshot=create_backup(tmp_path,"backend")
    (snapshot/"main.py").write_text("value=1\n")
    complete_backup(snapshot)
    assert restore_backup(tmp_path,"backend",snapshot.name)["changed"]==["main.py"]
    assert main.read_text()=="value=2\n"
    result=restore_backup(tmp_path,"backend",snapshot.name,apply=True)
    assert main.read_text()=="value=1\n"
    assert (Path(result["backup"])/"main.py").read_text()=="value=2\n"
    assert restore_backup(tmp_path,"backend",snapshot.name)["changed"]==[]

def test_incomplete_and_unexpected_files_rejected(tmp_path):
    main=tmp_path/"main.py"
    main.write_text("value=2\n")
    snapshot=create_backup(tmp_path,"backend")
    (snapshot/"main.py").write_text("value=1\n")
    with pytest.raises(ValueError):restore_backup(tmp_path,"backend",snapshot.name,apply=True)
    complete_backup(snapshot)
    (snapshot/".env").write_text("secret")
    with pytest.raises(ValueError):restore_backup(tmp_path,"backend",snapshot.name,apply=True)
    with pytest.raises(ValueError):restore_backup(tmp_path,"backend","../outside",apply=True)
    assert main.read_text()=="value=2\n"
    assert not (tmp_path/".env").exists()


def test_restore_rejects_inaccessible_nested_directory(tmp_path,monkeypatch):
    main=tmp_path/"main.py"
    main.write_bytes(b"value=2")
    snapshot=create_backup(tmp_path,"backend")
    (snapshot/"main.py").write_bytes(b"value=1")
    nested=snapshot/"nested"
    nested.mkdir()
    complete_backup(snapshot)
    original=Path.iterdir
    def fail(path):
        if path==nested:raise PermissionError("cannot enumerate")
        return original(path)
    monkeypatch.setattr(Path,"iterdir",fail)
    with pytest.raises(PermissionError,match="cannot enumerate"):
        restore_backup(tmp_path,"backend",snapshot.name,apply=True)
    assert main.read_bytes()==b"value=2"


def test_restore_rejects_live_edit_after_planning(tmp_path,monkeypatch):
    from pyweb import upgrade_space
    main=tmp_path/"main.py"
    main.write_bytes(b"value=2")
    snapshot=create_backup(tmp_path,"backend")
    (snapshot/"main.py").write_bytes(b"value=1")
    complete_backup(snapshot)
    def edit(*args,**kwargs):
        main.write_bytes(b"value=3")
    monkeypatch.setattr(upgrade_space,"check_upgrade_space",edit)
    with pytest.raises(ValueError,match="changed during restore planning"):
        restore_backup(tmp_path,"backend",snapshot.name,apply=True)
    assert main.read_bytes()==b"value=3"


@pytest.mark.parametrize("external_edit",[False,True])
def test_restore_rollback_preserves_external_edits(tmp_path,monkeypatch,external_edit):
    from pyweb import upgrade_atomic
    public=tmp_path/"frontend"/"public"
    public.mkdir(parents=True)
    (public.parent/"package.json").write_text("{}")
    first=public/"mss-config.js"
    second=public/"mss-workspace.js"
    first.write_bytes(b"current config")
    second.write_bytes(b"current workspace")
    snapshot=create_backup(tmp_path,"frontend")
    (snapshot/first.name).write_bytes(b"old config")
    (snapshot/second.name).write_bytes(b"old workspace")
    complete_backup(snapshot)
    original=upgrade_atomic.atomic_write
    def fail(destination,content):
        if destination==second:
            if external_edit:first.write_bytes(b"external edit")
            raise OSError("injected failure")
        return original(destination,content)
    monkeypatch.setattr(upgrade_atomic,"atomic_write",fail)
    with pytest.raises(ValueError if external_edit else OSError):
        restore_backup(tmp_path,"frontend",snapshot.name,apply=True)
    assert first.read_bytes()==(b"external edit" if external_edit else b"current config")
    assert second.read_bytes()==b"current workspace"


def test_restore_estimate_is_read_only(tmp_path):
    from pyweb.upgrade_backups import list_backups
    live=tmp_path/"main.py"
    live.write_bytes(b"value=2")
    snapshot=create_backup(tmp_path,"backend")
    (snapshot/"main.py").write_bytes(b"value=1")
    complete_backup(snapshot)
    before=list_backups(tmp_path)
    result=restore_backup(tmp_path,"backend",snapshot.name,estimate_space=True)
    assert result["disk_space"][0]["breakdown"]["backup_bytes"]>0
    assert result["backup"] is None
    assert list_backups(tmp_path)==before
    assert live.read_bytes()==b"value=2"


def test_restore_rejects_redirected_live_file(tmp_path,monkeypatch):
    from pyweb import upgrade_backups
    live=tmp_path/"main.py"
    live.write_bytes(b"value=2")
    snapshot=create_backup(tmp_path,"backend")
    (snapshot/"main.py").write_bytes(b"value=1")
    complete_backup(snapshot)
    original=upgrade_backups._redirected
    monkeypatch.setattr(upgrade_backups,"_redirected",lambda path: path==live or original(path))
    with pytest.raises(ValueError,match="redirected restore path"):
        restore_backup(tmp_path,"backend",snapshot.name)
    assert live.read_bytes()==b"value=2"

def test_restore_rejects_redirected_frontend(tmp_path,monkeypatch):
    from pyweb import upgrade_backups
    frontend=tmp_path/"frontend"
    frontend.mkdir()
    (frontend/"package.json").write_text("{}")
    snapshot=create_backup(tmp_path,"frontend")
    complete_backup(snapshot)
    original=upgrade_backups._redirected
    monkeypatch.setattr(upgrade_backups,"_redirected",lambda path: path==frontend or original(path))
    with pytest.raises(ValueError,match="Expected generated frontend"):
        restore_backup(tmp_path,"frontend",snapshot.name)
