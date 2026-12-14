import importlib.util
import tomllib
from pathlib import Path

def test_companion_metadata_and_exports():
    root=Path(__file__).resolve().parents[1]
    pkg=root/"packages/spark"
    core=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    meta=tomllib.loads((pkg/"pyproject.toml").read_text())["project"]
    assert meta["version"]==core["version"]
    assert meta["dependencies"]==["mss-pyweb=="+core["version"]]
    spec=importlib.util.spec_from_file_location("mss_pyweb_spark",pkg/"src/mss_pyweb_spark/__init__.py")
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert set(module.__all__)==set(["SaaSPlans","CachedPlans"]) | set(["BillingContext","require_capabilities"]) | {"capabilities_router"}
    assert all(callable(getattr(module,n)) for n in module.__all__)


def test_integrated_exports_resolve_to_core():
    import importlib
    path=Path(__file__).resolve().parents[1]/"packages/spark/src/mss_pyweb_spark/__init__.py"
    spec=importlib.util.spec_from_file_location("mss_pyweb_spark",path)
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    for module,name in [["spark_route_guard","BillingContext"],["spark_route_guard","require_capabilities"]]:
        assert name in companion.__all__
        assert getattr(companion,name) is getattr(importlib.import_module('pyweb.'+module),name)
    assert len(companion.__all__)==len(set(companion.__all__))


def test_capability_router_public_api():
    from pyweb.spark_capabilities_api import capabilities_router
    spec=importlib.util.spec_from_file_location("spark_management",Path(__file__).resolve().parents[1]/"packages/spark/src/mss_pyweb_spark/__init__.py")
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    assert "capabilities_router" in companion.__all__
    assert companion.capabilities_router is capabilities_router
