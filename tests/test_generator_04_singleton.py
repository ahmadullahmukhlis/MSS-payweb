from pathlib import Path
import ast
import pytest
from pyweb.cli import main

def test_singleton(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    assert main(["make:controller","ProfileController","--singleton"])==0
    node=ast.parse(Path("app/controllers/ProfileController.py").read_text()).body[-1]
    assert {m.name for m in node.body}=={"show","edit","update"}
    assert all(len(m.args.args)==1 for m in node.body)
