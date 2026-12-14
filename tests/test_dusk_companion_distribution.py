import importlib
import importlib.util
from pathlib import Path
import tomllib

def test_dusk_companion_contract():
    root=Path(__file__).resolve().parents[1]/"packages"/"dusk"
    manifest=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    assert manifest["name"]=="mss-pyweb-dusk"
    assert "mss-pyweb=="+manifest["version"] in manifest["dependencies"]
    spec=importlib.util.spec_from_file_location("mss_pyweb_dusk",root/"src"/"mss_pyweb_dusk"/"__init__.py")
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    expected=["Browser","browser_session","InteractiveBrowser","Scope","capture_failure"]
    assert companion.__all__==expected and len(expected)==len(set(expected))
    for mod,names in [["dusk",["Browser","browser_session"]],["dusk_interactions",["InteractiveBrowser","Scope"]],["dusk_artifacts",["capture_failure"]]]:
        core=importlib.import_module("pyweb."+mod)
        for symbol in names:assert getattr(companion,symbol) is getattr(core,symbol)
