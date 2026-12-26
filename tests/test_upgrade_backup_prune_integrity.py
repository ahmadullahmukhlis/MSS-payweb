import os
import pytest
from pyweb.upgrade_backups import create_backup,complete_backup,prune_backups,migrate_legacy_backups

def test_prune_retains_unverified_corrupt_and_recent_valid(tmp_path):
    snapshots=[]
    for index in range(5):
        snapshot=create_backup(tmp_path,"backend")
        (snapshot/"main.py").write_bytes(b"value=1")
        complete_backup(snapshot)
        snapshots.append(snapshot)
    (snapshots[4]/".mss-manifest.json").unlink()
    (snapshots[3]/"main.py").write_bytes(b"damaged")
    for index,snapshot in enumerate(snapshots):
        stamp=1700000000+index*4
        os.utime(snapshot,(stamp,stamp))
    expected=[str(snapshots[1]),str(snapshots[0])]
    assert prune_backups(tmp_path,kind="backend",keep=1)==expected
    assert all(snapshot.exists() for snapshot in snapshots)
    assert prune_backups(tmp_path,kind="backend",keep=1,apply=True)==expected
    assert all(snapshot.exists() for snapshot in snapshots[2:])

def test_migrate_never_replaces_existing_destination(tmp_path):
    source=tmp_path/"frontend-backup-legacy"
    source.mkdir()
    (source/"source.txt").write_text("source")
    destination=tmp_path/".mss"/"backups"/"frontend"/source.name
    destination.mkdir(parents=True)
    (destination/"existing.txt").write_text("existing")
    with pytest.raises(ValueError,match="destination already exists"):
        migrate_legacy_backups(tmp_path,apply=True)
    assert (source/"source.txt").read_text()=="source"
    assert (destination/"existing.txt").read_text()=="existing"
