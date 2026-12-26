from pathlib import Path
from shutil import copy2
import pytest
from pyweb.upgrade_backups import create_backup,complete_backup,record_upgrade_changes,restore_backup

def test_restore_conflict_and_explicit_override(tmp_path):
    live=tmp_path/"main.py"
    live.write_bytes(b"value=1")
    snapshot=create_backup(tmp_path,"backend")
    copy2(live,snapshot/"main.py")
    record_upgrade_changes(snapshot,tmp_path,{live:b"value=2"})
    live.write_bytes(b"value=2")
    complete_backup(snapshot)
    assert restore_backup(tmp_path,"backend",snapshot.name)["conflicts"]==[]
    live.write_bytes(b"value=3")
    preview=restore_backup(tmp_path,"backend",snapshot.name)
    assert preview["conflicts"]==["main.py"]
    with pytest.raises(ValueError,match="newer edits"):
        restore_backup(tmp_path,"backend",snapshot.name,apply=True)
    assert live.read_bytes()==b"value=3"
    result=restore_backup(tmp_path,"backend",snapshot.name,apply=True,allow_conflicts=True)
    assert live.read_bytes()==b"value=1"
    safety=Path(result["backup"])
    assert restore_backup(tmp_path,"backend",safety.name)["conflicts"]==[]
    restore_backup(tmp_path,"backend",safety.name,apply=True)
    assert live.read_bytes()==b"value=3"
