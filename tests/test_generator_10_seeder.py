from pathlib import Path
import ast
import pytest
from pyweb.cli import main

def test_seeder(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    assert main(["make:model","Product","-s"])==0
    path=Path("database/seeders/ProductSeeder.py")
    source=path.read_text()
    ast.parse(source)
    assert "with db.transaction()" in source
    assert "Product.create(session, name=value)" in source
