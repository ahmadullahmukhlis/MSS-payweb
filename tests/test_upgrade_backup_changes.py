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


import json
import pytest

@pytest.mark.parametrize("patch",[
    {"path":None},{"path":"../outside"},{"path":"a//b"},{"path":"a\\b"},
    {"operation":"unknown"},{"before_sha256":"bad"},{"after_sha256":True},
])
def test_invalid_change_record(tmp_path,patch):
    backup=create_backup(tmp_path,"backend")
    row={"path":"main.py","operation":"replace","before_sha256":"0"*64,"after_sha256":"1"*64}
    row.update(patch)
    (backup/".mss-changes.json").write_text(json.dumps({"version":1,"changes":[row]}))
    complete_backup(backup)
    with pytest.raises(ValueError):
        backup_changes(tmp_path,"backend",backup.name)

def test_duplicate_change_path(tmp_path):
    backup=create_backup(tmp_path,"backend")
    row={"path":"main.py","operation":"create","before_sha256":None,"after_sha256":"1"*64}
    (backup/".mss-changes.json").write_text(json.dumps({"version":1,"changes":[row,row]}))
    complete_backup(backup)
    with pytest.raises(ValueError,match="Duplicate change path"):
        backup_changes(tmp_path,"backend",backup.name)
