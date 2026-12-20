from pathlib import Path
import ast
import pytest
from pyweb.cli import main

def test_requests(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    assert main(["make:controller","ProductController","--api","--requests"])==0
    for action in ("Store","Update"):
        name=action+"ProductRequest"
        path=Path("app/requests")/(name+".py")
        scope={};exec(compile(path.read_text(),str(path),"exec"),scope)
        from pydantic import ValidationError
        assert scope[name](name="Product").name=="Product"
        with pytest.raises(ValidationError):scope[name](name="",unknown=True)
    assert "payload: StoreProductRequest" in Path("app/controllers/ProductController.py").read_text()
