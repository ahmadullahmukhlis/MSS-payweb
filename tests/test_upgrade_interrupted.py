import json
from shutil import copy2
import pytest
from pyweb.upgrade_backups import create_backup,record_upgrade_changes,inspect_interrupted_upgrade,complete_backup

def test_interrupted_upgrade_inspection(tmp_path):
    live=tmp_path/"main.py"
    live.write_bytes(b"value=1")
    backup=create_backup(tmp_path,"backend")
    assert inspect_interrupted_upgrade(tmp_path,"backend",backup.name)["status"]=="no-inventory"
    copy2(live,backup/"main.py")
    record_upgrade_changes(backup,tmp_path,{live:b"value=2"})
    live.write_bytes(b"value=2")
    result=inspect_interrupted_upgrade(tmp_path,"backend",backup.name)
    assert result["trusted"] is False
    assert result["changes"]==[{"path":"main.py","operation":"replace","state":"matches-upgrade","original_copy_matches":True}]
    live.write_bytes(b"value=3")
    assert inspect_interrupted_upgrade(tmp_path,"backend",backup.name)["changes"][0]["state"]=="modified"
    assert live.read_bytes()==b"value=3"
    complete_backup(backup)
    with pytest.raises(ValueError,match="completed"):
        inspect_interrupted_upgrade(tmp_path,"backend",backup.name)

def test_unmanaged_inventory_path_rejected(tmp_path):
    backup=create_backup(tmp_path,"backend")
    (backup/".mss-changes.json").write_text(json.dumps({"version":1,"changes":[{"path":"../outside","operation":"create","before_sha256":None,"after_sha256":"0"*64}]}))
    with pytest.raises(ValueError,match="path"):
        inspect_interrupted_upgrade(tmp_path,"backend",backup.name)


@pytest.mark.parametrize("payload",['{"version":true,"changes":[]}','{"version":1,"version":1,"changes":[]}','{"version":1,"changes":[],"unknown":0}'])
def test_interrupted_rejects_ambiguous_metadata(tmp_path,payload):
    from pyweb.upgrade_backups import create_backup,inspect_interrupted_upgrade
    backup=create_backup(tmp_path,"backend")
    (backup/".mss-changes.json").write_text(payload)
    with pytest.raises(ValueError,match="Invalid change inventory"):
        inspect_interrupted_upgrade(tmp_path,"backend",backup.name)


def test_interrupted_created_file_missing_is_reported(tmp_path):
    from pyweb.upgrade_backups import create_backup,record_upgrade_changes,inspect_interrupted_upgrade
    backup=create_backup(tmp_path,"backend")
    live=tmp_path/"main.py"
    record_upgrade_changes(backup,tmp_path,{live:b"new"})
    result=inspect_interrupted_upgrade(tmp_path,"backend",backup.name)
    assert result["changes"][0]["state"]=="missing"
    assert result["changes"][0]["original_copy_matches"] is None
    assert not live.exists()


def test_interrupted_summary_counts_states_and_invalid_originals(tmp_path):
    live=tmp_path/"main.py"
    live.write_bytes(b"value=1")
    backup=create_backup(tmp_path,"backend")
    record_upgrade_changes(backup,tmp_path,{live:b"value=2"})
    live.write_bytes(b"value=2")
    result=inspect_interrupted_upgrade(tmp_path,"backend",backup.name)
    assert result["summary"]=={"total":1,"states":{"matches-original":0,"matches-upgrade":1,"missing":0,"modified":0},"missing_or_invalid_original_copies":1}
    assert result["trusted"] is False
    assert live.read_bytes()==b"value=2"
