import importlib
import importlib.util
from pathlib import Path

def test_companion_runtime_api_identity():
    path=Path(__file__).resolve().parents[1]/"packages/passport/src/mss_pyweb_passport/__init__.py"
    spec=importlib.util.spec_from_file_location("mss_pyweb_passport",path)
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    for module,name in [["passport_machine_admin","MachineClientAdmin"],["passport_machine_scope","require_machine_clients"]]:
        assert name in companion.__all__
        assert getattr(companion,name) is getattr(importlib.import_module("pyweb."+module),name)
    assert len(companion.__all__)==len(set(companion.__all__))
