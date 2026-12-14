import os
from types import SimpleNamespace
import pytest
from pyweb.herd import Project
from pyweb.herd_environments import Environments
def test_explicit_project_interpreter(tmp_path):
    (tmp_path/"main.py").write_text("")
    service=Environments([Project("demo",tmp_path,8000)])
    with pytest.raises(ValueError):service.command("demo")
    calls=[]
    def runner(argv,**kw):
        calls.append(argv)
        folder=tmp_path/".venv";folder.mkdir()
        (folder/"pyvenv.cfg").write_text("home = /usr/bin")
        exe=folder/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        exe.parent.mkdir();exe.write_text("")
        return SimpleNamespace(returncode=0)
    exe=service.initialize("demo",runner=runner)
    assert calls[0][1:3]==["-m","venv"]
    assert service.command("demo")[0]==str(exe)
    assert service.command("demo")[4:6]==["--host","127.0.0.1"]
    with pytest.raises(FileExistsError):service.initialize("demo",runner=runner)
    assert service.test("demo",runner=lambda argv,**kw:SimpleNamespace(returncode=3))==3
