import importlib.util
from pathlib import Path

spec=importlib.util.spec_from_file_location("parity_acceptance",Path(__file__).resolve().parents[1]/"scripts/parity_acceptance.py")
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

def test_group_progress_counts_only_verified():
    items=[]
    for index in range(11):
        item={"id":f"core-http.item-{index}","group":"core-http","kind":"core","status":"submitted-unverified","criterion":"Test","evidence":"Test"}
        items.append(item)
    items[0].update(status="verified",verification={"commit":"a"*40,"run":"https://github.com/owner/repo/actions/runs/1","checks":"test"})
    ledger={"schema_version":1,"target":"Laravel","items":items}
    result=module.progress_by_group(ledger)["core-http"]
    assert result["verified"]==1
    assert result["remaining_acceptance"]==10
    assert result["next_minimum_verified"]==1
    assert result["verified_percent"]==9.09
    assert items[1]["status"]=="submitted-unverified"

def test_rounds_target_up():
    ledger={"schema_version":1,"target":"Laravel","items":[{"id":f"core-http.item-{i}","group":"core-http","kind":"core","status":"gap","criterion":"Test","evidence":"Test"} for i in range(11)]}
    assert module.progress_by_group(ledger)["core-http"]["next_minimum_verified"]==2
