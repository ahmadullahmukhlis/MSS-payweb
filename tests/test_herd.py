import pytest
from pyweb.herd import Project,Workspaces

def test_registry_and_foreground_launcher(tmp_path):
    root=tmp_path/"demo";root.mkdir();(root/"main.py").write_text("app=None")
    project=Project("demo",root,8001)
    workspace=Workspaces([project])
    path=workspace.save(tmp_path/"registry.json")
    assert path.stat().st_mode&0o777==0o600
    loaded=Workspaces.load(path)
    seen=[]
    def runner(argv,**kwargs):
        seen.append((argv,kwargs))
        return type("Result",(),{"returncode":0})()
    assert loaded.run("demo",runner=runner)==0
    assert seen[0][1]["cwd"]==root and seen[0][1]["shell"] is False
    assert "127.0.0.1" in seen[0][0]
    with pytest.raises(FileExistsError):workspace.save(path)
    with pytest.raises(ValueError):Workspaces([project,Project("other",root,8001)])
