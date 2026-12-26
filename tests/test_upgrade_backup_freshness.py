import os
import time
import pytest
from pyweb.upgrade_backups import create_backup,complete_backup,backup_report

def test_backup_freshness(tmp_path):
    now=time.time()
    snapshot=create_backup(tmp_path,"backend")
    (snapshot/"main.py").write_bytes(b"value=1")
    complete_backup(snapshot)
    marker=snapshot/".mss-complete"
    os.utime(marker,(now-7200,now-7200))
    report=backup_report(tmp_path,"backend",max_age_hours=1)
    assert not report["healthy"]
    assert report["issues"][0]["reason"]=="no-fresh-verified-backup"
    assert backup_report(tmp_path,"backend",max_age_hours=3)["healthy"]
    os.utime(marker,(now-60,now-60))
    assert backup_report(tmp_path,"backend",max_age_hours=1)["healthy"]
    assert not backup_report(tmp_path,max_age_hours=1)["healthy"]
    os.utime(marker,(now+7200,now+7200))
    assert not backup_report(tmp_path,"backend",max_age_hours=1)["healthy"]

@pytest.mark.parametrize("hours",[0,-1,True,1.5])
def test_invalid_freshness_policy(tmp_path,hours):
    with pytest.raises(ValueError,match="positive integer"):
        backup_report(tmp_path,max_age_hours=hours)


def test_freshness_reports_future_snapshot_even_with_valid_recovery_point(tmp_path):
    import os,time
    from pyweb.upgrade_backups import create_backup,complete_backup,backup_report
    valid=create_backup(tmp_path,"backend")
    complete_backup(valid)
    future=create_backup(tmp_path,"backend")
    complete_backup(future)
    stamp=time.time()+3600
    os.utime(future/".mss-complete",(stamp,stamp))
    report=backup_report(tmp_path,"backend",max_age_hours=24)
    assert report["healthy"] is False
    assert any(issue["reason"]=="future-completion-timestamp" and issue["name"]==future.name for issue in report["issues"])
    assert report["summary"]["backend"]["newest_verified_age_hours"]>=0
