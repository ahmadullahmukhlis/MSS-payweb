import runpy
from pathlib import Path
from types import SimpleNamespace
import pytest

@pytest.mark.parametrize("exports",[["entry","entry"],["_hidden"],["bad-name"],[[]],["missing"]])
def test_wheel_gate_rejects_invalid_public_exports(monkeypatch,exports):
    script=Path(__file__).resolve().parents[1]/"scripts/check_companion_wheels.py"
    verify=runpy.run_path(str(script))["verify"]
    env=verify.__globals__
    monkeypatch.setitem(env,"version",lambda _:"0.4.0a3")
    monkeypatch.setitem(env,"distributions",lambda:[SimpleNamespace(metadata={"Name":"mss-pyweb-demo"},version="0.4.0a3")])
    module=SimpleNamespace(__all__=exports,entry=lambda:None,_hidden=1)
    setattr(module,"bad-name",1)
    monkeypatch.setattr(env["importlib"],"import_module",lambda _:module)
    with pytest.raises(ValueError,match="Invalid companion import contract"):
        verify()
