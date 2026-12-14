import json,runpy
from pathlib import Path
from copy import deepcopy
import pytest

ROOT=Path(__file__).resolve().parents[1]
MODULE=runpy.run_path(str(ROOT/"scripts/parity_acceptance.py"))
def inventory():return json.loads((ROOT/"docs/PARITY-ACCEPTANCE.json").read_text())

def test_inventory_counts_and_grouping():
    data=inventory();result=MODULE["summary"](data)
    assert result["criteria"]==len(data["items"])
    assert result["remaining_acceptance"]==result["criteria"]-result["verified"]
    assert sum(result["states"].values())==result["criteria"]
    assert len({i["group"] for i in data["items"] if i["kind"]=="package"})>=33
    assert MODULE["summary"](data,"socialite")["groups"]==1

def test_duplicate_and_unsupported_status_fail():
    data=inventory();data["items"].append(deepcopy(data["items"][0]))
    with pytest.raises(ValueError,match="duplicate"):MODULE["summary"](data)
    data=inventory();data["items"][0]["status"]="done"
    with pytest.raises(ValueError):MODULE["summary"](data)

def test_verified_requires_evidence():
    data=inventory();item=data["items"][0];item["status"]="verified";item.pop("verification",None)
    with pytest.raises(ValueError,match="require commit"):MODULE["summary"](data)
    item["verification"]={"commit":"a"*40,"run":"https://github.com/example/project/actions/runs/123","checks":"Example acceptance test"}
    assert MODULE["summary"](data)["verified"]>=1

def test_strict_gate_returns_failure_for_incomplete_inventory():
    assert MODULE["main"](["--inventory",str(ROOT/"docs/PARITY-ACCEPTANCE.json"),"--group","socialite","--require-complete"])==1
