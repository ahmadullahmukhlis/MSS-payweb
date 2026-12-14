import importlib
import importlib.util
from pathlib import Path
import tomllib

def test_pulse_companion_contract():
    root=Path(__file__).resolve().parents[1]/"packages"/"pulse"
    manifest=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    assert manifest["name"]=="mss-pyweb-pulse"
    assert "mss-pyweb=="+manifest["version"] in manifest["dependencies"]
    spec=importlib.util.spec_from_file_location("mss_pyweb_pulse",root/"src"/"mss_pyweb_pulse"/"__init__.py")
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    expected=["Pulse","series","pulse_router"]
    assert companion.__all__==expected and len(expected)==len(set(expected))
    for mod,names in [["pulse",["Pulse"]],["pulse_series",["series","pulse_router"]]]:
        core=importlib.import_module("pyweb."+mod)
        for symbol in names:assert getattr(companion,symbol) is getattr(core,symbol)
