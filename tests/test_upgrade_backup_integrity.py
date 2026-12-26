import pytest
from pyweb.upgrade_backups import create_backup,complete_backup,verify_backup,restore_backup

def test_integrity_and_restore(tmp_path):
    live=tmp_path/"main.py"
    live.write_text("value=2\n")
    backup=create_backup(tmp_path,"backend")
    saved=backup/"main.py"
    saved.write_text("value=1\n")
    complete_backup(backup)
    assert verify_backup(tmp_path,"backend",backup.name)=={"status":"verified","files":1}
    saved.write_text("value=3\n")
    with pytest.raises(ValueError,match="integrity mismatch"):
        restore_backup(tmp_path,"backend",backup.name,apply=True)
    assert live.read_text()=="value=2\n"

@pytest.mark.parametrize("change",["add","remove"])
def test_inventory_changes(tmp_path,change):
    backup=create_backup(tmp_path,"backend")
    saved=backup/"main.py"
    saved.write_text("value=1\n")
    complete_backup(backup)
    if change=="remove":saved.unlink()
    else:(backup/"unexpected").write_text("extra")
    with pytest.raises(ValueError,match="integrity mismatch"):
        verify_backup(tmp_path,"backend",backup.name)

def test_old_snapshot_unverified(tmp_path):
    backup=create_backup(tmp_path,"backend")
    (backup/"main.py").write_text("value=1\n")
    (backup/".mss-complete").write_text("1\n")
    assert verify_backup(tmp_path,"backend",backup.name)["status"]=="unverified"
    with pytest.raises(ValueError,match="no integrity manifest"):
        restore_backup(tmp_path,"backend",backup.name)


@pytest.mark.parametrize("marker",[b"",b"1",b"invalid",b"1\nextra"])
def test_invalid_completion_marker(tmp_path,marker):
    backup=create_backup(tmp_path,"backend")
    complete_backup(backup)
    (backup/".mss-complete").write_bytes(marker)
    with pytest.raises(ValueError,match="completion marker"):
        verify_backup(tmp_path,"backend",backup.name)

def test_legacy_windows_marker(tmp_path):
    backup=create_backup(tmp_path,"backend")
    complete_backup(backup)
    (backup/".mss-complete").write_bytes(b"1\r\n")
    assert verify_backup(tmp_path,"backend",backup.name)["status"]=="verified"

@pytest.mark.parametrize("manifest",[
    '{"version":1,"version":1,"files":{}}',
    '{"version":true,"files":{}}',
    '{"version":1,"files":{"a":{"sha256":"bad","size":1}}}',
])
def test_invalid_manifest_schema(tmp_path,manifest):
    backup=create_backup(tmp_path,"backend")
    complete_backup(backup)
    (backup/".mss-manifest.json").write_text(manifest)
    with pytest.raises(ValueError,match="manifest"):
        verify_backup(tmp_path,"backend",backup.name)


def test_redirected_backup_directory_rejected(tmp_path,monkeypatch):
    import pyweb.upgrade_backups as backups
    directory=tmp_path/".mss"
    directory.mkdir()
    original=backups._redirected
    monkeypatch.setattr(backups,"_redirected",lambda path:path==directory or original(path))
    with pytest.raises(ValueError,match="redirected backup directory"):
        create_backup(tmp_path,"backend")
    assert not (directory/"backups").exists()

def test_redirected_nested_snapshot_rejected(tmp_path,monkeypatch):
    import pyweb.upgrade_backups as backups
    snapshot=create_backup(tmp_path,"backend")
    nested=snapshot/"nested"
    nested.mkdir()
    original=backups._redirected
    monkeypatch.setattr(backups,"_redirected",lambda path:path==nested or original(path))
    with pytest.raises(ValueError,match="reparse point"):
        complete_backup(snapshot)
    assert not (snapshot/".mss-complete").exists()

def test_reparse_attribute_detection(monkeypatch,tmp_path):
    from types import SimpleNamespace
    from pathlib import Path
    import stat
    import pyweb.upgrade_backups as backups
    monkeypatch.setattr(Path,"lstat",lambda self:SimpleNamespace(st_mode=stat.S_IFDIR,st_file_attributes=0x400))
    assert backups._redirected(tmp_path)


def test_listing_does_not_mark_invalid_completion_as_complete(tmp_path):
    from pyweb import upgrade_backups as backups
    snapshot=backups.create_backup(tmp_path,"backend")
    backups.complete_backup(snapshot)
    (snapshot/".mss-complete").write_bytes(b"invalid")
    assert backups.list_backups(tmp_path,"backend")[0]["completed"] is False
    assert backups.prune_backups(tmp_path,kind="backend",apply=True)==[]
    assert snapshot.exists()

def test_listing_does_not_follow_redirected_completion_marker(tmp_path,monkeypatch):
    from pyweb import upgrade_backups as backups
    snapshot=backups.create_backup(tmp_path,"backend")
    backups.complete_backup(snapshot)
    marker=snapshot/".mss-complete"
    original=backups._redirected
    monkeypatch.setattr(backups,"_redirected",lambda path:path==marker or original(path))
    assert backups.list_backups(tmp_path,"backend")[0]["completed"] is False
    assert backups.prune_backups(tmp_path,kind="backend",apply=True)==[]


def test_manifest_rejects_unknown_envelope_field(tmp_path):
    import json
    backup=create_backup(tmp_path,"backend")
    complete_backup(backup)
    (backup/".mss-manifest.json").write_text(json.dumps({"version":1,"files":{},"unknown":True}))
    with pytest.raises(ValueError,match="manifest"):
        verify_backup(tmp_path,"backend",backup.name)

def test_manifest_uses_bounded_binary_read(tmp_path,monkeypatch):
    from pathlib import Path
    backup=create_backup(tmp_path,"backend")
    complete_backup(backup)
    original=Path.read_text
    def reject(path,*args,**kwargs):
        if path==backup/".mss-manifest.json":raise AssertionError("Unbounded manifest read")
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,"read_text",reject)
    assert verify_backup(tmp_path,"backend",backup.name)["status"]=="verified"


def test_snapshot_inventory_rejects_replaced_file(tmp_path,monkeypatch):
    from pathlib import Path
    from pyweb import upgrade_backups as backups
    backup=create_backup(tmp_path,"backend")
    saved=backup/"main.py"
    saved.write_bytes(b"original")
    original=Path.open
    def replace_before_open(path,*args,**kwargs):
        if path==saved and args and args[0]=="rb":
            replacement=backup/"replacement"
            replacement.write_bytes(b"changed")
            replacement.replace(saved)
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,"open",replace_before_open)
    with pytest.raises(ValueError,match="identity changed"):
        backups._snapshot_inventory(backup)
    assert not (backup/".mss-complete").exists()


def test_completion_rejects_existing_manifest(tmp_path):
    backup=create_backup(tmp_path,"backend")
    manifest=backup/".mss-manifest.json"
    manifest.write_bytes(b"existing")
    with pytest.raises(ValueError,match="manifest already exists"):
        complete_backup(backup)
    assert manifest.read_bytes()==b"existing"
    assert not (backup/".mss-complete").exists()

def test_completion_rejects_redirected_root(tmp_path,monkeypatch):
    from pyweb import upgrade_backups as backups
    backup=create_backup(tmp_path,"backend")
    original=backups._redirected
    monkeypatch.setattr(backups,"_redirected",lambda path:path==backup or original(path))
    with pytest.raises(ValueError,match="Invalid snapshot directory"):
        complete_backup(backup)
    assert not (backup/".mss-manifest.json").exists()


@pytest.mark.parametrize("name",["../outside","/absolute","nested//file",".mss-complete",".mss-manifest.json"])
def test_manifest_rejects_invalid_file_path(tmp_path,name):
    import json
    backup=create_backup(tmp_path,"backend")
    complete_backup(backup)
    (backup/".mss-manifest.json").write_text(json.dumps({"version":1,"files":{name:{"size":0,"sha256":"0"*64}}}))
    with pytest.raises(ValueError,match="Invalid manifest file path"):
        verify_backup(tmp_path,"backend",backup.name)


def test_snapshot_writer_rejects_nonportable_path(tmp_path):
    import os
    if os.name=="nt":pytest.skip("Windows prohibits colon in filenames")
    backup=create_backup(tmp_path,"backend")
    (backup/"invalid:name").write_bytes(b"data")
    with pytest.raises(ValueError,match="Invalid manifest file path"):
        complete_backup(backup)
    assert not (backup/".mss-complete").exists()
    assert not (backup/".mss-manifest.json").exists()
