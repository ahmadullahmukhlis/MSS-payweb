from pathlib import Path
import ast
import pytest
from pyweb.cli import main

def test_api(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    assert main(["make:controller","ProductController","--api"])==0
    node=ast.parse(Path("app/controllers/ProductController.py").read_text()).body[-1]
    assert {m.name for m in node.body}=={"index","store","show","update","destroy"}
    with pytest.raises(SystemExit):main(["make:controller","Other","--api","--resource"])
