import json
import pytest
from pyweb.cli import main
from pyweb.cli_command_search import find_commands, suggestions

def test_search():
    rows=[{"name":"make:model","description":"Generate database model"},{"name":"db:check","description":"Probe database"}]
    assert find_commands(rows,query="DATABASE model")==rows[:1]
    assert find_commands(rows,namespace="DB")==rows[1:]
    assert suggestions("make:modle",[r["name"] for r in rows])==["make:model"]

def test_cli_search(tmp_path,monkeypatch,capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["list","--namespace","make","--search","controller"])==0
    output=capsys.readouterr().out
    assert "make:controller" in output
    assert "queue:work" not in output
    assert main(["commands:list","--namespace","make","--search","controller"])==0
    assert any(row["name"]=="make:controller" for row in json.loads(capsys.readouterr().out))

def test_typo(tmp_path,monkeypatch,capsys):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as exc:
        main(["make:modle"])
    assert exc.value.code==2
    assert "Did you mean:" in capsys.readouterr().err

def test_help_typo(tmp_path,monkeypatch,capsys):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as exc:
        main(["help","make:modle"])
    assert exc.value.code==2
    assert "make:model" in capsys.readouterr().err
