from collections import namedtuple
import pytest
from pyweb.upgrade_backups import backup_report,create_backup

Usage=namedtuple("Usage","total used free")

def test_storage_policy(tmp_path,monkeypatch):
    monkeypatch.setattr("shutil.disk_usage",lambda path:Usage(100,60,40))
    result=backup_report(tmp_path,min_free_bytes=41)
    assert result["storage_policy_passed"] is False
    assert len(result["storage_checks"])==2
    assert result["healthy"] is None
    assert not (tmp_path/".mss").exists()
    result=backup_report(tmp_path,"frontend",min_free_bytes=40)
    assert result["storage_policy_passed"] is True
    assert len(result["storage_checks"])==1

def test_storage_uses_backup_location(tmp_path,monkeypatch):
    snapshot=create_backup(tmp_path,"backend")
    monkeypatch.setattr("shutil.disk_usage",lambda path:Usage(100,90,10) if path==snapshot.parent else Usage(100,0,100))
    result=backup_report(tmp_path,"backend",min_free_bytes=20)
    assert result["storage_policy_passed"] is False
    assert result["storage_checks"][0]["path"]==str(snapshot.parent)

@pytest.mark.parametrize("value",[-1,True,1.5])
def test_invalid_storage_policy(tmp_path,value):
    with pytest.raises(ValueError,match="non-negative"):
        backup_report(tmp_path,min_free_bytes=value)


def test_storage_query_error_fails_policy_without_aborting_report(tmp_path,monkeypatch):
    import shutil
    from pyweb.upgrade_backups import backup_directory,backup_report
    directory=backup_directory(tmp_path,"backend",create=True)
    original=shutil.disk_usage
    def query(path):
        if path==directory:raise OSError("capacity unavailable")
        return original(path)
    monkeypatch.setattr(shutil,"disk_usage",query)
    report=backup_report(tmp_path,"backend",min_free_bytes=1)
    assert report["storage_policy_passed"] is False
    assert report["storage_checks"][0]["free_bytes"] is None
    assert any(issue["reason"]=="storage-capacity-unavailable" for issue in report["issues"])
