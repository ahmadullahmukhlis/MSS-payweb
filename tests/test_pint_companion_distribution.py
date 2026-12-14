import importlib
import importlib.util
from pathlib import Path
import tomllib

def test_pint_companion_contract():
    root=Path(__file__).resolve().parents[1]/"packages"/"pint"
    manifest=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    assert manifest["name"]=="mss-pyweb-pint"
    assert "mss-pyweb=="+manifest["version"] in manifest["dependencies"]
    spec=importlib.util.spec_from_file_location("mss_pyweb_pint",root/"src"/"mss_pyweb_pint"/"__init__.py")
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    expected=["run_quality","changed","quality_changed","render_preset","install_preset"]
    assert companion.__all__==expected and len(expected)==len(set(expected))
    for mod,names in [["quality",["run_quality"]],["quality_changed",["changed","quality_changed"]],["quality_presets",["render_preset","install_preset"]]]:
        core=importlib.import_module("pyweb."+mod)
        for symbol in names:assert getattr(companion,symbol) is getattr(core,symbol)
