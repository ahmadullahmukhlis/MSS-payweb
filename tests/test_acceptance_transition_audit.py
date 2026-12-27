import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from parity_transition import compare

def ledger(status="gap",identity="core-http.a",criterion="HTTP"):
    row={"id":identity,"group":"core-http","kind":"core","criterion":criterion,"evidence":"test","status":status}
    if status=="verified":row["verification"]={"commit":"a"*40,"run":"https://github.com/owner/repo/actions/runs/1","checks":"test"}
    return {"schema_version":1,"target":"Laravel","items":[row]}

def test_progress():
    assert compare(ledger(),ledger("verified"))["newly_verified"]==["core-http.a"]

def test_regressions():
    assert compare(ledger("verified"),ledger())["lost_verification"]==["core-http.a"]
    assert compare(ledger("verified"),ledger(identity="core-http.b"))["verified_removed"]==["core-http.a"]
    assert compare(ledger("verified"),ledger("verified",criterion="Changed"))["verified_redefined"]==["core-http.a"]

def test_target_change():
    after=ledger();after["target"]="Other"
    with pytest.raises(ValueError):compare(ledger(),after)
