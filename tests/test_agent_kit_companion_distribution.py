import importlib
import importlib.util
from pathlib import Path
import tomllib

def test_agent_kit_companion_contract():
    root=Path(__file__).resolve().parents[1]/"packages"/"agent-kit"
    manifest=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    assert manifest["name"]=="mss-pyweb-agent-kit"
    assert "mss-pyweb=="+manifest["version"] in manifest["dependencies"]
    spec=importlib.util.spec_from_file_location("mss_pyweb_agent_kit",root/"src"/"mss_pyweb_agent_kit"/"__init__.py")
    companion=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(companion)
    expected=["agent_kit_router","AgentRuns","AgentRun"]
    expected += ["enqueue_run","agent_job","queued_agent_router","run_page","delete_run","cancel_pending_run"]
    expected += ["stalled_runs","reconcile_abandoned","prune_terminal_runs"]
    assert companion.__all__==expected and len(expected)==len(set(expected))
    for mod,names in [["agent_kit",["agent_kit_router"]],["persistent_agent_runs",["AgentRuns","AgentRun"]]]+[["agent_kit_queue",["enqueue_run","agent_job","queued_agent_router"]],["agent_run_inventory",["run_page","delete_run"]],["agent_run_cancel",["cancel_pending_run"]],["agent_run_reconciliation",["stalled_runs","reconcile_abandoned"]],["agent_run_retention",["prune_terminal_runs"]]]:
        core=importlib.import_module("pyweb."+mod)
        for symbol in names:assert getattr(companion,symbol) is getattr(core,symbol)
