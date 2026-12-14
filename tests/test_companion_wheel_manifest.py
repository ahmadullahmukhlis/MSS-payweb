import runpy
from pathlib import Path
from types import SimpleNamespace
import pytest

def test_missing_companion_fails_gate(tmp_path,monkeypatch):
    pkg=tmp_path/"packages"/"demo"
    pkg.mkdir(parents=True)
    (pkg/"pyproject.toml").write_text('[project]\nname="mss-pyweb-demo"\n')
    script=Path(__file__).resolve().parents[1]/"scripts/check_companion_wheels.py"
    verify=runpy.run_path(str(script))["verify"]
    env=verify.__globals__
    monkeypatch.setitem(env,"version",lambda _: "0.4.0a3")
    monkeypatch.setitem(env,"distributions",lambda:[])
    with pytest.raises(ValueError,match="missing: mss-pyweb-demo"):
        verify(tmp_path)
    item=SimpleNamespace(metadata={"Name":"MSS_PyWeb_Demo"},version="0.4.0a3")
    monkeypatch.setitem(env,"distributions",lambda:[item])
    monkeypatch.setattr(env["importlib"],"import_module",lambda name:SimpleNamespace(__all__=["entry"],entry=lambda:None))
    assert verify(tmp_path)==["mss-pyweb-demo"]
    monkeypatch.setitem(env,"distributions",lambda:[item,item])
    with pytest.raises(ValueError,match="Duplicate installed companion"):
        verify(tmp_path)
