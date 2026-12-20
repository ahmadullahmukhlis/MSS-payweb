from pathlib import Path
import ast
import pytest
from pyweb.cli import main

def test_all(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    assert main(["make:model","Product","--all"])==0
    for p in ("app/models/Product.py","app/controllers/ProductController.py","app/requests/StoreProductRequest.py","app/requests/UpdateProductRequest.py","database/factories/ProductFactory.py","database/seeders/ProductSeeder.py","app/policies/ProductPolicy.py"):
        assert Path(p).is_file()
        ast.parse(Path(p).read_text())
    assert len(list(Path("database/migrations").glob("*_create_products.py")))==1
