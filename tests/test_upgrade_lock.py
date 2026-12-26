import os
import subprocess
import sys
import pytest
from pyweb.upgrade_lock import upgrade_lock,serialize_apply

def test_nested_lock_and_release(tmp_path):
    with upgrade_lock(tmp_path):
        with upgrade_lock(tmp_path):
            assert (tmp_path/".mss"/"upgrade.lock").is_file()
    with upgrade_lock(tmp_path):pass

def test_release_after_exception(tmp_path):
    with pytest.raises(RuntimeError):
        with upgrade_lock(tmp_path):raise RuntimeError("failed")
    with upgrade_lock(tmp_path):pass

def test_preview_remains_read_only(tmp_path):
    @serialize_apply
    def operation(root,*,apply=False):return apply
    assert operation(tmp_path) is False
    assert not (tmp_path/".mss").exists()
    assert operation(tmp_path,apply=True) is True

def test_second_process_cannot_acquire(tmp_path):
    script="from pyweb.upgrade_lock import upgrade_lock\nimport sys\nwith upgrade_lock(sys.argv[1]): pass"
    with upgrade_lock(tmp_path):
        result=subprocess.run([sys.executable,"-c",script,str(tmp_path)],capture_output=True,text=True,timeout=15)
        assert result.returncode!=0
        assert "Another upgrade or backup operation" in result.stderr
    result=subprocess.run([sys.executable,"-c",script,str(tmp_path)],capture_output=True,text=True,timeout=15)
    assert result.returncode==0,result.stderr
