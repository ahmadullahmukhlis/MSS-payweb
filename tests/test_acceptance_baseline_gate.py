import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from parity_transition import advancement

def ledger(count,verified=()):
    rows=[]
    for i in range(count):
        row={"id":f"core-http.item-{i}","group":"core-http","kind":"core","criterion":"HTTP","evidence":"test","status":"gap"}
        if i in verified:row.update(status="verified",verification={"commit":"a"*40,"run":"https://github.com/a/b/actions/runs/1","checks":"test"})
        rows.append(row)
    return {"schema_version":1,"target":"Laravel","items":rows}

def test_ceiling():
    assert not advancement(ledger(11),ledger(11,[0]))["passed"]
    assert advancement(ledger(11),ledger(11,[0,1]))["passed"]

def test_new_items_not_counted():
    assert not advancement(ledger(11),ledger(13,[11,12]))["passed"]

def test_removed_baseline():
    assert not advancement(ledger(11),ledger(10,[0,1]))["passed"]

def test_lost_verification():
    assert not advancement(ledger(11,[0]),ledger(11,[1,2]))["passed"]
