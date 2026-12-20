import importlib,sys
from pathlib import Path
import pytest
from fastapi import FastAPI

@pytest.fixture
def package(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/wayfinder/src"))
    return importlib.import_module("mss_pyweb_wayfinder")

@pytest.fixture
def app():
    a=FastAPI()
    @a.get("/products/{id}",name="products.show")
    def show(id:int):return id
    return a

def test_exports(package):assert all(hasattr(package,n) for n in package.__all__)
def test_generation(package,app):assert "products.show" in package.generate(app,names=["products.show"])
def test_form(package,app):assert "export function form" in package.generate(app,names=["products.show"])
def test_export(package,app,tmp_path):
    p=tmp_path/"routes.ts"
    assert package.export_routes(app,names=["products.show"],output=p)==p
    assert p.read_text()==package.generate(app,names=["products.show"])
def test_no_overwrite(package,app,tmp_path):
    p=tmp_path/"routes.ts";p.write_text("original")
    with pytest.raises(FileExistsError):package.export_routes(app,names=["products.show"],output=p)
    assert p.read_text()=="original"
def test_explicit_overwrite(package,app,tmp_path):
    p=tmp_path/"routes.ts";p.write_text("original")
    package.export_routes(app,names=["products.show"],output=p,overwrite=True)
    assert "products.show" in p.read_text()
def test_budget(package,app,tmp_path):
    p=tmp_path/"routes.ts"
    with pytest.raises(ValueError):package.export_routes(app,names=["products.show"],output=p,max_bytes=1)
    assert not p.exists()
def test_suffix(package,app,tmp_path):
    with pytest.raises(ValueError):package.export_routes(app,names=["products.show"],output=tmp_path/"routes.js")
def test_unknown(package,app,tmp_path):
    p=tmp_path/"routes.ts";p.write_text("original")
    with pytest.raises(ValueError):package.export_routes(app,names=["missing"],output=p,overwrite=True)
    assert p.read_text()=="original"
def test_cleanup(package,app,tmp_path):
    package.export_routes(app,names=["products.show"],output=tmp_path/"routes.ts")
    assert sorted(p.name for p in tmp_path.iterdir())==["routes.ts"]
