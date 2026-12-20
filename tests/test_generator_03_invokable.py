from pathlib import Path
import ast
import pytest
from pyweb.cli import main

def test_invokable(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    assert main(["make:controller","SearchController","--invokable"])==0
    path=Path("app/controllers/SearchController.py")
    scope={};exec(compile(path.read_text(),str(path),"exec"),scope)
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as err:scope["SearchController"]()()
    assert err.value.status_code==501
