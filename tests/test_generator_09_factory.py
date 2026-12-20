from pathlib import Path
import ast
import pytest
from pyweb.cli import main

def test_factory(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    assert main(["make:model","FactoryProduct","-f"])==0
    path=Path("database/factories/FactoryProductFactory.py")
    source=path.read_text()
    ast.parse(source)
    assert "session.add(model)" in source and "return FactoryProduct(name=name)" in source
