import pytest
from pyweb.upgrade_backups import create_backup,complete_backup,verify_backup,restore_backup

def test_integrity_and_restore(tmp_path):
    live=tmp_path/"main.py"
    live.write_text("value=2\n")
    backup=create_backup(tmp_path,"backend")
    saved=backup/"main.py"
    saved.write_text("value=1\n")
    complete_backup(backup)
    assert verify_backup(tmp_path,"backend",backup.name)=={"status":"verified","files":1}
    saved.write_text("value=3\n")
    with pytest.raises(ValueError,match="integrity mismatch"):
        restore_backup(tmp_path,"backend",backup.name,apply=True)
    assert live.read_text()=="value=2\n"

@pytest.mark.parametrize("change",["add","remove"])
def test_inventory_changes(tmp_path,change):
    backup=create_backup(tmp_path,"backend")
    saved=backup/"main.py"
    saved.write_text("value=1\n")
    complete_backup(backup)
    if change=="remove":saved.unlink()
    else:(backup/"unexpected").write_text("extra")
    with pytest.raises(ValueError,match="integrity mismatch"):
        verify_backup(tmp_path,"backend",backup.name)

def test_old_snapshot_unverified(tmp_path):
    backup=create_backup(tmp_path,"backend")
    (backup/"main.py").write_text("value=1\n")
    (backup/".mss-complete").write_text("1\n")
    assert verify_backup(tmp_path,"backend",backup.name)["status"]=="unverified"
    with pytest.raises(ValueError,match="no integrity manifest"):
        restore_backup(tmp_path,"backend",backup.name)
