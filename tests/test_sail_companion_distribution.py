import importlib
import importlib.util
from pathlib import Path
import tomllib

def test_sail_companion_contract():
    root=Path(__file__).resolve().parents[1]/"packages"/"sail"
    manifest=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    assert manifest["name"]=="mss-pyweb-sail"
    assert "mss-pyweb=="+manifest["version"] in manifest["dependencies"]
    spec=importlib.util.spec_from_file_location("mss_pyweb_sail",root/"src"/"mss_pyweb_sail"/"__init__.py")
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    expected=["install","run","overlay","write"]
    assert companion.__all__==expected and len(expected)==len(set(expected))
    for mod,names in [["docker_dev",["install","run"]],["sail_workers",["overlay","write"]]]:
        core=importlib.import_module("pyweb."+mod)
        for symbol in names:assert getattr(companion,symbol) is getattr(core,symbol)
