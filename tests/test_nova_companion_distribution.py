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
    assert set(module.__all__)==set(["Resource","AdminResources","admin_router","Action","RecordActions","action_router","CRUD","Mutation","crud_router","dashboard_router"]) | set(["filtered_page","execute_bulk"])
    assert all(callable(getattr(module,n)) for n in module.__all__)


def test_integrated_exports_resolve_to_core():
    import importlib
    path=Path(__file__).resolve().parents[1]/"packages/nova/src/mss_pyweb_nova/__init__.py"
    spec=importlib.util.spec_from_file_location("mss_pyweb_nova",path)
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    for module,name in [["nova_filters","filtered_page"],["nova_bulk_actions","execute_bulk"]]:
        assert name in companion.__all__
        assert getattr(companion,name) is getattr(importlib.import_module('pyweb.'+module),name)
    assert len(companion.__all__)==len(set(companion.__all__))
