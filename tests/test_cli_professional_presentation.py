import json
import pytest
from pyweb.cli import main

@pytest.mark.parametrize("args",[[],["list"],["--help"]])
def test_grouped_help(tmp_path,monkeypatch,capsys,args):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NO_COLOR","1")
    try:
        assert main(args)==0
    except SystemExit as exc:
        assert exc.code==0
    output=capsys.readouterr().out
    assert "MSS PayWeb" in output
    assert "Available commands:" in output
    assert "Create a new controller" in output
    assert "queue:work" in output
    assert "\x1b[" not in output
    assert "{new,ecosystem" not in output

def test_command_inventory_descriptions(tmp_path,monkeypatch,capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["commands:list"])==0
    rows=json.loads(capsys.readouterr().out)
    assert all(row["description"] for row in rows)
    assert any(row["name"]=="make:controller" for row in rows)

def test_command_help(tmp_path,monkeypatch,capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["help","make:controller"])==0
    assert "Create a new controller" in capsys.readouterr().out

def test_explicit_color(tmp_path,monkeypatch,capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["list","--ansi"])==0
    assert "\x1b[" in capsys.readouterr().out
    assert main(["--no-ansi","list"])==0
    assert "\x1b[" not in capsys.readouterr().out

def test_invalid_command(tmp_path,monkeypatch,capsys):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as exc:main(["invalid-command"])
    assert exc.value.code==2
    assert "ERROR" in capsys.readouterr().err
