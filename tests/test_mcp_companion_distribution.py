import importlib
import importlib.util
from pathlib import Path
import tomllib

def test_mcp_companion_contract():
    root=Path(__file__).resolve().parents[1]/"packages"/"mcp"
    manifest=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    assert manifest["name"]=="mss-pyweb-mcp"
    assert "mss-pyweb=="+manifest["version"] in manifest["dependencies"]
    spec=importlib.util.spec_from_file_location("mss_pyweb_mcp",root/"src"/"mss_pyweb_mcp"/"__init__.py")
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    expected=["Tool","Resource","Prompt","create_server","run_stdio"]
    assert companion.__all__==expected and len(expected)==len(set(expected))
    for mod,names in [["mcp_server",["Tool","Resource","Prompt","create_server","run_stdio"]]]:
        core=importlib.import_module("pyweb."+mod)
        for symbol in names:assert getattr(companion,symbol) is getattr(core,symbol)
