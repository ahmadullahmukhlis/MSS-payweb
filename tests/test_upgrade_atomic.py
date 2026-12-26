from pathlib import Path
from collections import namedtuple
import os
import stat
import pytest
from pyweb.upgrade_atomic import atomic_write
from pyweb.upgrade_backups import create_backup,complete_backup,restore_backup,list_backups

def test_atomic_write_preserves_existing_file(tmp_path,monkeypatch):
    live=tmp_path/"main.py"
    live.write_bytes(b"original")
    def fail(*args):raise OSError("replacement failed")
    monkeypatch.setattr(Path,"replace",fail)
    with pytest.raises(OSError,match="replacement failed"):
        atomic_write(live,b"new")
    assert live.read_bytes()==b"original"
    assert list(tmp_path.iterdir())==[live]

def test_atomic_write_success(tmp_path):
    live=tmp_path/"main.py"
    live.write_bytes(b"original")
    if os.name!="nt":live.chmod(0o640)
    atomic_write(live,b"new")
    assert live.read_bytes()==b"new"
    if os.name!="nt":assert stat.S_IMODE(live.stat().st_mode)==0o640

def test_restore_rejects_insufficient_space(tmp_path,monkeypatch):
    live=tmp_path/"main.py"
    live.write_bytes(b"value=2")
    backup=create_backup(tmp_path,"backend")
    (backup/"main.py").write_bytes(b"value=1")
    complete_backup(backup)
    usage=namedtuple("Usage","total used free")
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:usage(100,99,1))
    with pytest.raises(ValueError,match="Insufficient free disk space"):
        restore_backup(tmp_path,"backend",backup.name,apply=True)
    assert live.read_bytes()==b"value=2"
    assert len(list_backups(tmp_path))==1
