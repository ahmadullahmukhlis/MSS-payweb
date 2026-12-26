import os
import pytest
from pyweb.upgrade_backups import (
    retention_policy, create_backup, complete_backup, apply_upgrade_retention,
)

def test_retention_configuration():
    assert retention_policy({}) is None
    assert retention_policy({"PYWEB_BACKUP_AUTO_PRUNE":"true"})==3
    assert retention_policy({"PYWEB_BACKUP_AUTO_PRUNE":"true","PYWEB_BACKUP_KEEP":"5"})==5
    for value in ("0","-1","abc","10000"):
        with pytest.raises(ValueError):
            retention_policy({"PYWEB_BACKUP_AUTO_PRUNE":"true","PYWEB_BACKUP_KEEP":value})
    with pytest.raises(ValueError):
        retention_policy({"PYWEB_BACKUP_AUTO_PRUNE":"maybe"})

def test_retention_protects_current_and_incomplete(tmp_path):
    paths=[]
    for index in range(5):
        path=create_backup(tmp_path,"frontend")
        complete_backup(path)
        os.utime(path,ns=((1700000000+index*4)*10**9,(1700000000+index*4)*10**9))
        paths.append(path)
    incomplete=create_backup(tmp_path,"frontend")
    backend=create_backup(tmp_path,"backend")
    complete_backup(backend)
    assert apply_upgrade_retention(tmp_path,"frontend",paths[0],None)=={}
    assert all(path.exists() for path in paths)
    result=apply_upgrade_retention(tmp_path,"frontend",paths[0],3)
    assert result["pruned"]==[str(paths[1])]
    assert paths[0].exists() and incomplete.exists() and backend.exists()

def test_cleanup_failure_is_reported(tmp_path,monkeypatch):
    def fail(*args,**kwargs):raise OSError("cleanup unavailable")
    monkeypatch.setattr("pyweb.upgrade_backups.prune_backups",fail)
    assert apply_upgrade_retention(tmp_path,"backend",tmp_path/"backup",3)=={"retention_warning":"cleanup unavailable"}


def test_retention_protects_relative_snapshot_path(tmp_path):
    from pyweb.upgrade_backups import prune_backups
    paths=[]
    for index in range(3):
        path=create_backup(tmp_path,"backend")
        complete_backup(path)
        os.utime(path,(1700000000+index*4,1700000000+index*4))
        paths.append(path)
    removed=prune_backups(tmp_path,kind="backend",keep=1,apply=True,protect=(paths[0].relative_to(tmp_path),))
    assert removed==[str(paths[1])]
    assert paths[0].exists() and paths[2].exists()

def test_invalid_protected_path_prevents_pruning(tmp_path):
    from pyweb.upgrade_backups import prune_backups
    first=create_backup(tmp_path,"backend")
    complete_backup(first)
    second=create_backup(tmp_path,"backend")
    complete_backup(second)
    with pytest.raises(ValueError,match="Invalid protected backup path"):
        prune_backups(tmp_path,kind="backend",keep=1,apply=True,protect=(tmp_path,))
    assert first.exists() and second.exists()


def test_retention_rejects_replaced_snapshot(tmp_path,monkeypatch):
    from pyweb import upgrade_backups as backups
    old=backups.create_backup(tmp_path,"backend")
    backups.complete_backup(old)
    new=backups.create_backup(tmp_path,"backend")
    backups.complete_backup(new)
    os.utime(old,(1700000000,1700000000))
    os.utime(new,(1700000004,1700000004))
    original=backups.verify_snapshot
    calls=0
    moved=tmp_path/"preserved"
    def replace(path):
        nonlocal calls
        result=original(path)
        if path==old:
            calls+=1
            if calls==2:
                old.rename(moved)
                old.mkdir()
                (old/"external").write_bytes(b"keep")
        return result
    monkeypatch.setattr(backups,"verify_snapshot",replace)
    with pytest.raises(ValueError,match="identity changed"):
        backups.prune_backups(tmp_path,kind="backend",keep=1,apply=True)
    assert (old/"external").read_bytes()==b"keep"
    assert moved.exists() and new.exists()
