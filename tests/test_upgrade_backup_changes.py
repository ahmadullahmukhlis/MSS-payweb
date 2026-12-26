from pyweb.upgrade_backups import create_backup,complete_backup,record_upgrade_changes,backup_changes
from shutil import copy2

def test_upgrade_change_inventory(tmp_path):
    original=tmp_path/"main.py"
    original.write_text("value=1")
    created=tmp_path/"new.py"
    backup=create_backup(tmp_path,"backend")
    copy2(original,backup/"main.py")
    record_upgrade_changes(backup,tmp_path,{original:b"value=2",created:b"value=3"})
    original.write_bytes(b"value=2")
    created.write_bytes(b"value=3")
    complete_backup(backup)
    rows=backup_changes(tmp_path,"backend",backup.name)
    assert [row["operation"] for row in rows]==["replace","create"]
    assert all(row["state"]=="matches-upgrade" for row in rows)
    original.write_bytes(b"value=1")
    created.write_bytes(b"value=4")
    rows=backup_changes(tmp_path,"backend",backup.name)
    assert [row["state"] for row in rows]==["matches-original","modified-or-missing"]


import json
import pytest

@pytest.mark.parametrize("patch",[
    {"path":None},{"path":"../outside"},{"path":"a//b"},{"path":"a\\b"},
    {"operation":"unknown"},{"before_sha256":"bad"},{"after_sha256":True},
])
def test_invalid_change_record(tmp_path,patch):
    backup=create_backup(tmp_path,"backend")
    row={"path":"main.py","operation":"replace","before_sha256":"0"*64,"after_sha256":"1"*64}
    row.update(patch)
    (backup/".mss-changes.json").write_text(json.dumps({"version":1,"changes":[row]}))
    complete_backup(backup)
    with pytest.raises(ValueError):
        backup_changes(tmp_path,"backend",backup.name)

def test_duplicate_change_path(tmp_path):
    backup=create_backup(tmp_path,"backend")
    row={"path":"main.py","operation":"create","before_sha256":None,"after_sha256":"1"*64}
    (backup/".mss-changes.json").write_text(json.dumps({"version":1,"changes":[row,row]}))
    complete_backup(backup)
    with pytest.raises(ValueError,match="Duplicate change path"):
        backup_changes(tmp_path,"backend",backup.name)


def test_writer_rejects_unmanaged_snapshot(tmp_path):
    outside=tmp_path/"other"
    outside.mkdir()
    with pytest.raises(ValueError,match="managed snapshot"):
        record_upgrade_changes(outside,tmp_path,{tmp_path/"main.py":b"new"})
    assert not (outside/".mss-changes.json").exists()

def test_writer_rejects_completed_snapshot(tmp_path):
    backup=create_backup(tmp_path,"backend")
    complete_backup(backup)
    with pytest.raises(ValueError,match="already completed"):
        record_upgrade_changes(backup,tmp_path,{tmp_path/"main.py":b"new"})

def test_writer_rejects_non_bytes_and_duplicate_paths(tmp_path):
    backup=create_backup(tmp_path,"backend")
    live=tmp_path/"main.py"
    with pytest.raises(ValueError,match="must be bytes"):
        record_upgrade_changes(backup,tmp_path,{live:"new"})
    with pytest.raises(ValueError,match="Duplicate change path"):
        record_upgrade_changes(backup,tmp_path,{live:b"one",str(live):b"two"})
    assert not (backup/".mss-changes.json").exists()

def test_writer_rejects_symlinked_parent(tmp_path):
    backup=create_backup(tmp_path,"backend")
    actual=tmp_path/"actual"
    actual.mkdir()
    link=tmp_path/"link"
    try:link.symlink_to(actual,target_is_directory=True)
    except (OSError,NotImplementedError):pytest.skip("Symlink creation unavailable")
    with pytest.raises(ValueError,match="Symlinked change path"):
        record_upgrade_changes(backup,tmp_path,{link/"main.py":b"new"})


@pytest.mark.parametrize("operation",["read","write"])
def test_inventory_rejects_redirected_ancestor(tmp_path,monkeypatch,operation):
    from pyweb import upgrade_backups
    directory=tmp_path/"frontend"
    directory.mkdir()
    live=directory/"asset.js"
    live.write_bytes(b"old")
    backup=create_backup(tmp_path,"frontend")
    if operation=="read":
        record_upgrade_changes(backup,tmp_path,{live:b"new"})
        complete_backup(backup)
    original=upgrade_backups._redirected
    monkeypatch.setattr(upgrade_backups,"_redirected",lambda path:path==directory or original(path))
    with pytest.raises(ValueError,match="redirected ancestor"):
        if operation=="read":backup_changes(tmp_path,"frontend",backup.name)
        else:record_upgrade_changes(backup,tmp_path,{live:b"new"})
    assert live.read_bytes()==b"old"
    if operation=="write":assert not (backup/".mss-changes.json").exists()

def test_inventory_writer_streams_original_checksum(tmp_path,monkeypatch):
    import hashlib
    from pathlib import Path
    live=tmp_path/"main.py"
    payload=b"x"*(2*1024*1024)
    live.write_bytes(payload)
    backup=create_backup(tmp_path,"backend")
    original=Path.read_bytes
    def reject(path):
        if path==live:raise AssertionError("Original must be streamed")
        return original(path)
    monkeypatch.setattr(Path,"read_bytes",reject)
    rows=record_upgrade_changes(backup,tmp_path,{live:b"new"})
    assert rows[0]["before_sha256"]==hashlib.sha256(payload).hexdigest()


def test_inventory_rejects_unknown_metadata_fields(tmp_path):
    backup=create_backup(tmp_path,"backend")
    (backup/".mss-changes.json").write_text(json.dumps({"version":1,"changes":[],"unexpected":True}))
    complete_backup(backup)
    with pytest.raises(ValueError,match="Invalid change inventory"):
        backup_changes(tmp_path,"backend",backup.name)

def test_inventory_reader_uses_bounded_binary_read(tmp_path,monkeypatch):
    from pathlib import Path
    backup=create_backup(tmp_path,"backend")
    record_upgrade_changes(backup,tmp_path,{tmp_path/"main.py":b"new"})
    complete_backup(backup)
    original=Path.read_text
    def reject(path,*args,**kwargs):
        if path==backup/".mss-changes.json":raise AssertionError("Unbounded text read")
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,"read_text",reject)
    assert len(backup_changes(tmp_path,"backend",backup.name))==1
