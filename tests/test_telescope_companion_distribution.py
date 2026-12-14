import importlib.util
import tomllib
from pathlib import Path

def test_companion_api():
    root=Path(__file__).resolve().parents[1]
    pkg=root/"packages/telescope"
    core=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    meta=tomllib.loads((pkg/"pyproject.toml").read_text())["project"]
    assert meta["version"]==core["version"]
    assert meta["dependencies"]==["mss-pyweb=="+core["version"]]
    spec=importlib.util.spec_from_file_location("mss_pyweb_telescope",pkg/"src/mss_pyweb_telescope/__init__.py")
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert set(module.__all__)=={"Diagnostics","RequestDiagnosticsMiddleware","Watchers","TraceReader","telescope_router","aggregates"} | set(["request_slo","prune_batch","trace_summary","request_detail"]) | set(["reports_router","query_budget"])
    assert all(callable(getattr(module,n)) for n in module.__all__)


def test_integrated_exports_resolve_to_core():
    import importlib
    path=Path(__file__).resolve().parents[1]/"packages/telescope/src/mss_pyweb_telescope/__init__.py"
    spec=importlib.util.spec_from_file_location("mss_pyweb_telescope",path)
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    for module,name in [["telescope_slo","request_slo"],["telescope_retention","prune_batch"],["telescope_trace_summary","trace_summary"],["telescope_request_detail","request_detail"]]:
        assert name in companion.__all__
        assert getattr(companion,name) is getattr(importlib.import_module('pyweb.'+module),name)
    assert len(companion.__all__)==len(set(companion.__all__))


def test_management_public_api():
    import importlib
    spec=importlib.util.spec_from_file_location("companion_management",Path(__file__).resolve().parents[1]/"packages/telescope/src/mss_pyweb_telescope/__init__.py")
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    for module,source,public in [["telescope_reports_api","reports_router","reports_router"],["telescope_query_budget","query_budget","query_budget"]]:
        assert public in companion.__all__
        assert getattr(companion,public) is getattr(importlib.import_module("pyweb."+module),source)
    assert len(companion.__all__)==len(set(companion.__all__))
