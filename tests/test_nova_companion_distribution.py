import importlib.util
import tomllib
from pathlib import Path

def test_companion_metadata_and_exports():
    root=Path(__file__).resolve().parents[1]
    pkg=root/"packages/nova"
    core=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    meta=tomllib.loads((pkg/"pyproject.toml").read_text())["project"]
    assert meta["version"]==core["version"]
    assert meta["dependencies"]==["mss-pyweb=="+core["version"]]
    spec=importlib.util.spec_from_file_location("mss_pyweb_nova",pkg/"src/mss_pyweb_nova/__init__.py")
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert set(module.__all__)==set(["Resource","AdminResources","admin_router","Action","RecordActions","action_router","CRUD","Mutation","crud_router","dashboard_router"])
    assert all(callable(getattr(module,n)) for n in module.__all__)
