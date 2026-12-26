from pyweb.upgrade_backups import create_backup,complete_backup,record_upgrade_changes,backup_changes
from shutil import copy2

def test_upgrade_change_inventory(tmp_path):
    original=tmp_path/"main.py"
    original.write_text("value=1")
    created=tmp_path/"new.py"
    backup=create_backup(tmp_path,"backend")
    copy2(original,backup/"main.py")
    record_upgrade_changes(backup,tmp_path,{original:b"value=2",created:b"value=3"})
    original.write_bytes(b"value=2")
    created.write_bytes(b"value=3")
    complete_backup(backup)
    rows=backup_changes(tmp_path,"backend",backup.name)
    assert [row["operation"] for row in rows]==["replace","create"]
    assert all(row["state"]=="matches-upgrade" for row in rows)
    original.write_bytes(b"value=1")
    created.write_bytes(b"value=4")
    rows=backup_changes(tmp_path,"backend",backup.name)
    assert [row["state"] for row in rows]==["matches-original","modified-or-missing"]
