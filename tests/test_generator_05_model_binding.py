from pathlib import Path
import ast
import pytest
from pyweb.cli import main

def test_model_binding(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    assert main(["make:controller","ProductController","--api","--model","Product"])==0
    source=Path("app/controllers/ProductController.py").read_text()
    ast.parse(source)
    assert "from app.models.Product import Product" in source
    assert "model_binding(db, Product, 'id', current_user=current_user, scope=scope)" in source
    assert "resource: Product = Depends(resolve)" in source
    with pytest.raises(SystemExit):main(["make:controller","Other","--model","../bad"])
