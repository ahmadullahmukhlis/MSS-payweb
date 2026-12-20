from pathlib import Path
import ast
import pytest
from pyweb.cli import main

def test_model_controller(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    assert main(["make:model","Product","-c"])==0
    assert Path("app/models/Product.py").is_file()
    source=Path("app/controllers/ProductController.py").read_text()
    ast.parse(source)
    assert "model_binding(db, Product" in source
