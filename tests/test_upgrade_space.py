from collections import namedtuple
import pytest
from pyweb.upgrade_space import check_upgrade_space

Usage=namedtuple("Usage","total used free")

def test_insufficient_storage_is_non_destructive(tmp_path,monkeypatch):
    live=tmp_path/"main.py"
    live.write_bytes(b"original")
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(100,99,1))
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","0")
    with pytest.raises(ValueError,match="Insufficient free disk space"):
        check_upgrade_space(tmp_path,"backend",{live:b"new"})
    assert live.read_bytes()==b"original"
    assert not (tmp_path/".mss").exists()

def test_sufficient_storage_and_reserve_validation(tmp_path,monkeypatch):
    monkeypatch.setattr("pyweb.upgrade_space.disk_usage",lambda path:Usage(10**9,0,10**9))
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","1024")
    live=tmp_path/"main.py"
    report=check_upgrade_space(tmp_path,"backend",{live:b"new"})
    assert report and report[0]["required_bytes"]>1024
    monkeypatch.setenv("PYWEB_BACKUP_FREE_RESERVE_BYTES","-1")
    with pytest.raises(ValueError,match="non-negative"):
        check_upgrade_space(tmp_path,"backend",{live:b"new"})
