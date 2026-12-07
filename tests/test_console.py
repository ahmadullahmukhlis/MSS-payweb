import json
import pytest
from pyweb.console import Command,Console,generate_command
from pyweb.cli import main

class Greeting(Command):
    name="greet:user"
    aliases=("greet",)
    description="Greet a user"
    def configure(self,parser):
        parser.add_argument("name")
        parser.add_argument("--times",type=int,default=1)
    def handle(self,args):
        for _ in range(args.times):self.info("Hello "+args.name)
        return 0

def test_register_and_capture():
    console=Console()
    console.register(Greeting())
    result=console.capture("greet",["Ali","--times","2"])
    assert result.code==0 and result.stdout=="Hello Ali\nHello Ali\n"
    assert console.capture("greet").code==2
    with pytest.raises(ValueError):console.register(Greeting())
    with pytest.raises(ValueError):console.call("missing")

def test_generator_discovery_and_cli(tmp_path,monkeypatch,capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path/"main.py").write_text("")
    assert main(["make:command","SendReport"])==0
    capsys.readouterr()
    assert main(["send-report","--name","Ali"])==0
    assert capsys.readouterr().out=="Hello Ali\n"
    assert main(["commands:list"])==0
    assert any(x["name"]=="send-report" for x in json.loads(capsys.readouterr().out))
    assert main(["help","send-report"])==0
    assert "--name" in capsys.readouterr().out
    with pytest.raises(FileExistsError):generate_command("SendReport")

def test_namespace_listing(tmp_path,monkeypatch,capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["commands:list","--namespace","queue"])==0
    rows=json.loads(capsys.readouterr().out)
    assert rows and all(x["name"].startswith("queue:") for x in rows)

def test_public_config(tmp_path,monkeypatch,capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path/"main.py").write_text("")
    (tmp_path/"config").mkdir()
    (tmp_path/"config/console.json").write_text(json.dumps({"public_keys":["app.name"]}))
    (tmp_path/"config/app.json").write_text(json.dumps({"name":"Demo","secret":"hidden"}))
    assert main(["config:get","app.name"])==0
    assert json.loads(capsys.readouterr().out)=="Demo"
    with pytest.raises(SystemExit):main(["config:get","app.secret"])
    assert "hidden" not in capsys.readouterr().out

def test_runner_exit_code(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    import pyweb.cli as cli
    calls=[]
    def run(args):
        calls.append(args)
        return 7
    monkeypatch.setattr(cli.subprocess,"call",run)
    assert main(["test:run","--","-q"])==7
    assert calls[0][-1]=="-q"

def test_conflicting_builtin(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path/"main.py").write_text("")
    folder=tmp_path/"app/commands"
    folder.mkdir(parents=True)
    (folder/"bad.py").write_text("from pyweb.console import Command\nclass Bad(Command):\n    name='list'\n")
    with pytest.raises(SystemExit):main(["list"])
