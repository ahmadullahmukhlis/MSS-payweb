import subprocess
from types import SimpleNamespace
import pytest
from pyweb.homestead import VM, run

def test_box_bound():
    with pytest.raises(ValueError):
        VM("a/"+"b"*161,"1.0")

def test_version_bound():
    with pytest.raises(ValueError):
        VM("a/b","1."+"2"*65)

def test_directory(tmp_path):
    p=tmp_path/"file"
    p.touch()
    with pytest.raises(NotADirectoryError):
        VM("a/b","1.0").write(p)

def test_timeout(tmp_path):
    VM("a/b","1.0").write(tmp_path)
    def runner(*args,**kwargs):
        assert kwargs["timeout"]==20
        return SimpleNamespace(returncode=0)
    assert run(tmp_path,"status",timeout=20,runner=runner)==0
    with pytest.raises(ValueError):
        run(tmp_path,"status",timeout=True,runner=runner)

def test_failure(tmp_path):
    VM("a/b","1.0").write(tmp_path)
    with pytest.raises(subprocess.CalledProcessError):
        run(tmp_path,"status",runner=lambda *a,**k:SimpleNamespace(returncode=2))
