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
