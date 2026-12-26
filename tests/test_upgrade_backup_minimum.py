import pytest
from pyweb.upgrade_backups import create_backup,complete_backup,backup_report

def test_minimum_verified_per_kind(tmp_path):
    report=backup_report(tmp_path,min_verified=1)
    assert report["healthy"] is False
    assert {issue["kind"] for issue in report["issues"]}=={"frontend","backend"}
    snapshot=create_backup(tmp_path,"backend")
    (snapshot/"main.py").write_bytes(b"value=1")
    complete_backup(snapshot)
    report=backup_report(tmp_path,"backend",min_verified=1)
    assert report["healthy"] is True
    assert report["summary"]["backend"]["verified"]==1
    assert backup_report(tmp_path,"backend",min_verified=2)["healthy"] is False
    assert backup_report(tmp_path,min_verified=1)["healthy"] is False
    (snapshot/"main.py").write_bytes(b"damaged")
    report=backup_report(tmp_path,"backend",min_verified=1)
    assert report["summary"]["backend"]["verified"]==0
    assert report["healthy"] is False

@pytest.mark.parametrize("minimum",[-1,True,1.5])
def test_invalid_minimum(tmp_path,minimum):
    with pytest.raises(ValueError,match="non-negative"):
        backup_report(tmp_path,min_verified=minimum)
