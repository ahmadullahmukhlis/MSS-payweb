from pathlib import Path
import ast
import pytest
from pyweb.cli import main

def test_combined(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    assert main(["make:model","Product","-mcr"])==0
    assert Path("app/models/Product.py").exists()
    assert Path("app/controllers/ProductController.py").exists()
    assert len(list(Path("database/migrations").glob("*.py")))==1
    assert not Path("app/requests/StoreProductRequest.py").exists()
def test_api_requests(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    assert main(["make:model","Product","-m","--api","--requests"])==0
    source=Path("app/controllers/ProductController.py").read_text()
    assert "def create(" not in source and "def edit(" not in source
    assert Path("app/requests/StoreProductRequest.py").exists()
def test_conflict(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    with pytest.raises(SystemExit):main(["make:model","Product","--resource","--api"])
    assert not Path("app").exists()
