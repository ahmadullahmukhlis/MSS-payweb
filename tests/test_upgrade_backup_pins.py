import os
import pytest
from pyweb.upgrade_backups import create_backup,complete_backup,set_backup_pin,prune_backups,list_backups,verify_backup

def test_pinned_backup_survives_retention(tmp_path):
    paths=[]
    for index in range(4):
        path=create_backup(tmp_path,"frontend")
        (path/"asset.js").write_text(str(index))
        complete_backup(path)
        timestamp=1700000000+index*4
        os.utime(path,(timestamp,timestamp))
        paths.append(path)
    oldest=paths[0]
    preview=set_backup_pin(tmp_path,"frontend",oldest.name)
    assert preview["changed"] and not preview["pinned"]
    assert set_backup_pin(tmp_path,"frontend",oldest.name,apply=True)["pinned"]
    assert verify_backup(tmp_path,"frontend",oldest.name)["status"]=="verified"
    assert any(row["pinned"] for row in list_backups(tmp_path))
    assert prune_backups(tmp_path,kind="frontend",keep=1,apply=True)==[str(paths[2]),str(paths[1])]
    assert oldest.exists() and paths[3].exists()
    assert set_backup_pin(tmp_path,"frontend",oldest.name,apply=True)["changed"] is False
    set_backup_pin(tmp_path,"frontend",oldest.name,pinned=False,apply=True)
    assert prune_backups(tmp_path,kind="frontend",keep=1,apply=True)==[str(oldest)]
    assert not oldest.exists()

def test_pin_rejects_invalid_name(tmp_path):
    with pytest.raises(ValueError):set_backup_pin(tmp_path,"backend","../outside",apply=True)


def test_redirected_snapshot_not_listed_or_pinned(tmp_path,monkeypatch):
    import pytest
    from pyweb import upgrade_backups as backups
    snapshot=backups.create_backup(tmp_path,"backend")
    backups.complete_backup(snapshot)
    original=backups._redirected
    monkeypatch.setattr(backups,"_redirected",lambda path:path==snapshot or original(path))
    assert backups.list_backups(tmp_path,"backend")==[]
    with pytest.raises(ValueError,match="Backup not found"):
        backups.set_backup_pin(tmp_path,"backend",snapshot.name,apply=True)
    assert snapshot.is_dir()

def test_redirected_pin_marker_blocks_retention(tmp_path,monkeypatch):
    import pytest
    from pyweb import upgrade_backups as backups
    snapshot=backups.create_backup(tmp_path,"backend")
    backups.complete_backup(snapshot)
    marker=backups._pin_path(snapshot)
    marker.write_bytes(b"1\n")
    original=backups._redirected
    monkeypatch.setattr(backups,"_redirected",lambda path:path==marker or original(path))
    with pytest.raises(ValueError,match="Invalid backup pin marker"):
        backups.prune_backups(tmp_path,kind="backend",apply=True)
    assert snapshot.is_dir()
    assert marker.read_bytes()==b"1\n"


def test_malformed_pin_marker_blocks_pruning(tmp_path):
    import pytest
    from pyweb import upgrade_backups as backups
    snapshot=backups.create_backup(tmp_path,"backend")
    backups.complete_backup(snapshot)
    marker=backups._pin_path(snapshot)
    marker.write_bytes(b"invalid")
    with pytest.raises(ValueError,match="Invalid backup pin marker"):
        backups.prune_backups(tmp_path,kind="backend",apply=True)
    assert snapshot.exists()
    assert marker.read_bytes()==b"invalid"

def test_legacy_crlf_pin_marker_is_supported(tmp_path):
    from pyweb import upgrade_backups as backups
    snapshot=backups.create_backup(tmp_path,"backend")
    backups.complete_backup(snapshot)
    backups._pin_path(snapshot).write_bytes(b"1\r\n")
    assert backups.list_backups(tmp_path,"backend")[0]["pinned"] is True
