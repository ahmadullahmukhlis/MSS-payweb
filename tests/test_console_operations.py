import pytest
from fastapi.testclient import TestClient
from pyweb import Application, Database
from pyweb.cli import main
from pyweb.maintenance import Maintenance
from pyweb.console_operations import completion, isolated_command, CommandBusy
from pyweb.distributed import Lease
from pyweb.console import Console,Command

def test_maintenance_cli_and_http(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path/"main.py").write_text("")
    app=Application()
    @app.get("/ping")
    def ping():return {"ok":True}
    client=TestClient(app)
    assert client.get("/ping").status_code==200
    assert main(["down","--retry","30"])==0
    response=client.get("/ping")
    assert response.status_code==503
    assert response.headers["retry-after"]=="30"
    assert main(["up"])==0
    assert client.get("/ping").status_code==200

def test_invalid_marker_fails_closed(tmp_path):
    m=Maintenance(tmp_path)
    m.down()
    m.path.write_text("broken")
    assert m.status()["active"]
    m.up()
    assert not m.status()["active"]

def test_completion():
    assert "route:list" in completion("bash",["route:list"])
    assert "_arguments" in completion("zsh",["route:list"])
    with pytest.raises(ValueError):completion("bash",["bad'"])

def test_isolation():
    db=Database("sqlite://")
    Lease.__table__.create(db.engine)
    try:
        with isolated_command(db,"example"):
            with pytest.raises(CommandBusy):
                with isolated_command(db,"example"):pass
        with isolated_command(db,"example"):pass
    finally:db.engine.dispose()

def test_provider():
    class Demo(Command):
        name="demo"
        def handle(self,args):return 0
    class Provider:
        def commands(self,console):console.register(Demo())
    assert Console().register_providers([Provider()]).call("demo")==0
