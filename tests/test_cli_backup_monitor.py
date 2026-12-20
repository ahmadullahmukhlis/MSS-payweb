import os
import pytest
from pyweb.cli_backup_monitor import record_event, history, health

def test_history(tmp_path):
    record_event(tmp_path,"sqlite_recovery",lambda:{"passed":True,"secret":"not recorded"})
    with pytest.raises(RuntimeError):
        record_event(tmp_path,"native_recovery",lambda:(_ for _ in ()).throw(RuntimeError("secret")))
    rows=history(tmp_path)
    assert len(rows)==2
    assert {r["status"] for r in rows}=={"completed","failed"}
    assert "secret" not in str(rows)

def test_health(tmp_path):
    backups=tmp_path/"backups"
    events=tmp_path/"events"
    backups.mkdir(mode=0o700)
    events.mkdir(mode=0o700)
    assert health(backups,events)["status"]=="attention"
    for name in ("test.enc","test.enc.manifest"):
        path=backups/name
        path.write_bytes(b"sample")
        path.chmod(0o600)
        os.utime(path,(100,100))
    record_event(events,"sqlite_recovery",lambda:{"passed":True})
    result=health(backups,events,now=200)
    assert result["status"]=="local_checks_ok"
    assert result["complete_file_pairs"]==1
    assert not result["application_recovery_verified"]
    assert health(backups,events,now=1000000)["status"]=="attention"

def test_failed_result(tmp_path):
    record_event(tmp_path,"sqlite_recovery",lambda:{"passed":False})
    assert history(tmp_path)[0]["status"]=="failed"
