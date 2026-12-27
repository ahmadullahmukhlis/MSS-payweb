import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from parity_transition import compare

def ledger(commit="a",run=1):
    return {"schema_version":1,"target":"Laravel","items":[{"id":"core-http.a","group":"core-http","kind":"core","criterion":"HTTP","evidence":"test","status":"verified","verification":{"commit":commit*40,"run":f"https://github.com/a/b/actions/runs/{run}","checks":"test"}}]}

def test_replacement_detected():
    report=compare(ledger(),ledger("b",2))
    assert report["verification_changes"][0]["id"]=="core-http.a"
    assert report["verification_changes"][0]["before"]["commit"]=="a"*40
    assert report["verification_changes"][0]["after"]["commit"]=="b"*40
    assert report["newly_verified"]==[]

def test_unchanged_proof():
    assert compare(ledger(),ledger())["verification_changes"]==[]
