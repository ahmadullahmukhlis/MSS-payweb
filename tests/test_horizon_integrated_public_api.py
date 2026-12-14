import importlib
import importlib.util
from pathlib import Path

def test_companion_runtime_api_identity():
    path=Path(__file__).resolve().parents[1]/"packages/horizon/src/mss_pyweb_horizon/__init__.py"
    spec=importlib.util.spec_from_file_location("mss_pyweb_horizon",path)
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    for module,name in [["horizon_worker_history","worker_history"],["horizon_job_backlog","job_backlog"],["horizon_expired_leases","expired_leases"]]:
        assert name in companion.__all__
        assert getattr(companion,name) is getattr(importlib.import_module("pyweb."+module),name)
    assert len(companion.__all__)==len(set(companion.__all__))
