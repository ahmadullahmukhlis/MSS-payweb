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
