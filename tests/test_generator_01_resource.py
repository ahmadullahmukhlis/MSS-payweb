from pathlib import Path
import ast
import pytest
from pyweb.cli import main

def test_resource_controller(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("main.py").touch()
    assert main(["make:controller","ProductController","--resource"])==0
    node=ast.parse(Path("app/controllers/ProductController.py").read_text()).body[-1]
    assert {m.name for m in node.body}=={"index","create","store","show","edit","update","destroy"}
    with pytest.raises(SystemExit):main(["make:controller","ProductController","--resource"])
