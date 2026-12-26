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
