from pathlib import Path
import ast
import pytest
from pyweb.cli import main

def test_policy(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path);Path("main.py").touch()
    assert main(["make:model","Product","--policy"])==0
    p=Path("app/policies/ProductPolicy.py");scope={}
    exec(compile(p.read_text(),str(p),"exec"),scope)
    policy=scope["ProductPolicy"]()
    assert all(getattr(policy,action)(object()) is False for action in ("view_any","view","create","update","delete","restore","force_delete"))
