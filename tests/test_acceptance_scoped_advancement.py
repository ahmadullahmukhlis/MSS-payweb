import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from parity_transition import advancement

def ledger(verified=()):
    rows=[]
    for group in ("core-http","core-db"):
        for i in range(11):
            key=f"{group}.item-{i}"
            row={"id":key,"group":group,"kind":"core","criterion":"Test","evidence":"test","status":"gap"}
            if key in verified:row.update(status="verified",verification={"commit":"a"*40,"run":"https://github.com/a/b/actions/runs/1","checks":"test"})
            rows.append(row)
    return {"schema_version":1,"target":"Laravel","items":rows}

def test_group_isolation():
    after=ledger(("core-http.item-0","core-http.item-1"))
    assert advancement(ledger(),after,group="core-http")["passed"]
    assert not advancement(ledger(),after,group="core-db")["passed"]
    assert not advancement(ledger(),after)["passed"]

def test_unknown_group():
    with pytest.raises(ValueError):advancement(ledger(),ledger(),group="unknown")
