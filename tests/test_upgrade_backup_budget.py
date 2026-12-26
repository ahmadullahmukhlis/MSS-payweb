import pytest
from pyweb.upgrade_backups import create_backup,complete_backup,backup_report

def test_backup_budget(tmp_path):
    frontend=create_backup(tmp_path,"frontend")
    (frontend/"asset.js").write_bytes(b"12345")
    backend=create_backup(tmp_path,"backend")
    (backend/"main.py").write_bytes(b"123456")
    assert backup_report(tmp_path,max_backup_bytes=11)["backup_budget"]["passed"]
    result=backup_report(tmp_path,max_backup_bytes=10)
    assert not result["backup_budget"]["passed"]
    assert result["backup_budget"]["known_bytes"]==11
    assert backup_report(tmp_path,"frontend",max_backup_bytes=5)["backup_budget"]["passed"]
    assert frontend.exists() and backend.exists()

def test_corruption_preserves_known_size(tmp_path):
    snapshot=create_backup(tmp_path,"backend")
    complete_backup(snapshot)
    (snapshot/"main.py").write_bytes(b"unexpected")
    result=backup_report(tmp_path,verify=True,max_backup_bytes=100000)
    assert result["backup_budget"]["passed"]
    assert result["backup_budget"]["unknown_snapshots"]==0
    assert result["healthy"] is False
    assert result["backups"][0]["bytes"]>0
    assert result["backups"][0]["size_error"] is None


def test_unknown_size_fails_budget(tmp_path,monkeypatch):
    from pathlib import Path
    snapshot=create_backup(tmp_path,"backend")
    original=Path.rglob
    def fail(path,pattern):
        if path==snapshot:raise OSError("scan failed")
        return original(path,pattern)
    monkeypatch.setattr(Path,"rglob",fail)
    result=backup_report(tmp_path,max_backup_bytes=100000)
    assert not result["backup_budget"]["passed"]
    assert result["backup_budget"]["unknown_snapshots"]==1
    assert result["summary"]["backend"]["unknown_sizes"]==1
    assert result["backups"][0]["size_error"]=="scan failed"

@pytest.mark.parametrize("value",[-1,True,1.5])
def test_invalid_budget(tmp_path,value):
    with pytest.raises(ValueError,match="non-negative"):
        backup_report(tmp_path,max_backup_bytes=value)
