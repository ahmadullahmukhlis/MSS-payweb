import importlib
import importlib.util
from pathlib import Path

def test_companion_runtime_api_identity():
    path=Path(__file__).resolve().parents[1]/"packages/scout/src/mss_pyweb_scout/__init__.py"
    spec=importlib.util.spec_from_file_location("mss_pyweb_scout",path)
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    for module,name in [["scout_sync","SearchSync"],["scout_batch_sync","enqueue_batch"],["scout_import_checkpoint","import_checkpoint"],["scout_search_api","search_router"],["scout_delete_batch","delete_documents"],["scout_settings","configure_index"]]:
        assert name in companion.__all__
        assert getattr(companion,name) is getattr(importlib.import_module("pyweb."+module),name)
    assert len(companion.__all__)==len(set(companion.__all__))


def test_management_public_api():
    import importlib
    spec=importlib.util.spec_from_file_location("companion_management",Path(__file__).resolve().parents[1]/"packages/scout/src/mss_pyweb_scout/__init__.py")
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    for module,source,public in [["scout_status_api","status_router","status_router"],["scout_health","index_health","index_health"]]:
        assert public in companion.__all__
        assert getattr(companion,public) is getattr(importlib.import_module("pyweb."+module),source)
    assert len(companion.__all__)==len(set(companion.__all__))
