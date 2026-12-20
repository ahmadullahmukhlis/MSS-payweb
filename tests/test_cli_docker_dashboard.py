import json
from io import StringIO
from types import SimpleNamespace
import pytest
from pyweb import cli_docker_dashboard as dashboard

def test_formats():
    row={"Service":"app","Name":"app-1","State":"running","Health":"healthy","Command":"secret"}
    expected=[{"Service":"app","Container":"app-1","State":"running","Health":"healthy"}]
    assert dashboard.parse_status(json.dumps([row]))==expected
    assert dashboard.parse_status(json.dumps(row)+"\n"+json.dumps(row))==expected*2
    assert dashboard.parse_status("")==[]

@pytest.mark.parametrize("value",["not json","[1]","null"])
def test_invalid(value):
    with pytest.raises(ValueError):dashboard.parse_status(value)

def test_command(tmp_path,monkeypatch):
    (tmp_path/dashboard.COMPOSE).write_text("{}")
    (tmp_path/dashboard.DIRECTORY).mkdir()
    (tmp_path/dashboard.DIRECTORY/"dev.env").write_text("")
    monkeypatch.setattr(dashboard.shutil,"which",lambda name:"/usr/bin/docker")
    calls=[]
    def run(command,**kwargs):
        calls.append(command)
        return SimpleNamespace(returncode=0,stdout='[{"Service":"db","State":"exited"}]')
    monkeypatch.setattr(dashboard.subprocess,"run",run)
    out=StringIO()
    assert dashboard.docker_status(tmp_path,as_json=True,stream=out)==0
    assert json.loads(out.getvalue())[0]["State"]=="exited"
    assert calls[0][-4:]==["ps","--all","--format","json"]

def test_failure(tmp_path,monkeypatch):
    (tmp_path/dashboard.COMPOSE).write_text("{}")
    (tmp_path/dashboard.DIRECTORY).mkdir()
    (tmp_path/dashboard.DIRECTORY/"dev.env").write_text("")
    monkeypatch.setattr(dashboard.shutil,"which",lambda name:"docker")
    monkeypatch.setattr(dashboard.subprocess,"run",lambda *a,**k:SimpleNamespace(returncode=7,stdout=""))
    out=StringIO()
    assert dashboard.docker_status(tmp_path,stream=out)==7
    assert out.getvalue()==""
