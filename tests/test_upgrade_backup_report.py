from pyweb.upgrade_backups import create_backup,complete_backup,backup_report,set_backup_pin

def test_empty_report_read_only(tmp_path):
    report=backup_report(tmp_path)
    assert report["backups"]==[]
    assert report["known_bytes"]==0
    assert report["disk_free_bytes"]>=0
    assert not (tmp_path/".mss").exists()

def test_report_inventory_and_corruption(tmp_path):
    snapshot=create_backup(tmp_path,"frontend")
    (snapshot/"asset.js").write_bytes(b"original")
    complete_backup(snapshot)
    set_backup_pin(tmp_path,"frontend",snapshot.name,apply=True)
    incomplete=create_backup(tmp_path,"backend")
    report=backup_report(tmp_path,verify=True)
    assert report["summary"]["frontend"]["pinned"]==1
    assert report["summary"]["backend"]["incomplete"]==1
    row=next(row for row in report["backups"] if row["name"]==snapshot.name)
    assert row["integrity"]=="verified"
    assert row["bytes"]>=8
    (snapshot/"asset.js").write_bytes(b"changed")
    report=backup_report(tmp_path,"frontend",verify=True)
    assert len(report["backups"])==1
    assert report["backups"][0]["integrity"]=="error"
    assert report["summary"]["frontend"]["errors"]==1
    assert incomplete.exists()


def test_report_distinguishes_invalid_completion_from_interruption(tmp_path):
    from pyweb.upgrade_backups import create_backup,complete_backup,backup_report
    snapshot=create_backup(tmp_path,"backend")
    complete_backup(snapshot)
    (snapshot/".mss-complete").write_bytes(b"broken")
    report=backup_report(tmp_path,"backend",verify=True)
    assert report["backups"][0]["integrity"]=="error"
    assert report["summary"]["backend"]["errors"]==1
    assert report["healthy"] is False
    assert snapshot.exists()


def test_report_aggregates_recovery_diagnostics(tmp_path):
    from pyweb.upgrade_backups import record_upgrade_changes
    live=tmp_path/"main.py"
    live.write_bytes(b"value=1")
    backup=create_backup(tmp_path,"backend")
    record_upgrade_changes(backup,tmp_path,{live:b"value=2"})
    create_backup(tmp_path,"backend")
    report=backup_report(tmp_path,"backend",inspect_incomplete=True)
    assert report["summary"]["backend"]["recovery"]=={"inspected":2,"errors":0,"without_inventory":1,"files":1,"missing_or_invalid_original_copies":1}
    assert live.read_bytes()==b"value=1"


def test_report_isolates_invalid_pin_metadata(tmp_path):
    from pyweb import upgrade_backups as backups
    broken=backups.create_backup(tmp_path,"backend")
    backups.complete_backup(broken)
    backups._pin_path(broken).write_bytes(b"invalid")
    good=backups.create_backup(tmp_path,"backend")
    backups.complete_backup(good)
    report=backups.backup_report(tmp_path,"backend",verify=True)
    rows={row["name"]:row for row in report["backups"]}
    assert rows[broken.name]["integrity"]=="error"
    assert rows[broken.name]["pinned"] is True
    assert rows[good.name]["integrity"]=="verified"
    assert report["healthy"] is False
    assert broken.exists() and good.exists()


def test_report_isolates_unreadable_completion_marker(tmp_path,monkeypatch):
    from pathlib import Path
    broken=create_backup(tmp_path,"backend")
    complete_backup(broken)
    good=create_backup(tmp_path,"backend")
    complete_backup(good)
    original=Path.open
    def deny(path,*args,**kwargs):
        if path==broken/".mss-complete":raise PermissionError("marker unreadable")
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,"open",deny)
    report=backup_report(tmp_path,"backend",verify=True)
    rows={row["name"]:row for row in report["backups"]}
    assert rows[broken.name]["integrity"]=="error"
    assert rows[broken.name]["completion_error"]=="marker unreadable"
    assert rows[good.name]["integrity"]=="verified"
    assert not report["healthy"]


def test_report_counts_redirected_snapshot_as_unknown_storage(tmp_path,monkeypatch):
    from pyweb import upgrade_backups as backups
    snapshot=create_backup(tmp_path,"backend")
    complete_backup(snapshot)
    original=backups._redirected
    monkeypatch.setattr(backups,"_redirected",lambda path:path==snapshot or original(path))
    report=backup_report(tmp_path,"backend",verify=True,max_backup_bytes=1000000)
    assert report["backups"][0]["integrity"]=="error"
    assert report["backups"][0]["bytes"] is None
    assert report["backup_budget"]["passed"] is False
    assert report["healthy"] is False
    assert snapshot.exists()


def test_report_flags_non_directory_managed_entry(tmp_path):
    from pyweb.upgrade_backups import backup_directory
    directory=backup_directory(tmp_path,"backend",create=True)
    invalid=directory/"backend-backup-invalid"
    invalid.write_bytes(b"not a snapshot")
    report=backup_report(tmp_path,"backend",verify=True,max_backup_bytes=1000000)
    row=report["backups"][0]
    assert row["name"]==invalid.name
    assert row["integrity"]=="error"
    assert row["bytes"] is None
    assert report["backup_budget"]["passed"] is False
    assert invalid.read_bytes()==b"not a snapshot"
