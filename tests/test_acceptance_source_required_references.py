import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from parity_source_evidence import audit_sources

def ledger():
    return {"schema_version":1,"target":"Laravel","items":[{"id":"core-http.a","group":"core-http","kind":"core","criterion":"HTTP","evidence":"PR #123","status":"implemented-unverified"},{"id":"core-http.b","group":"core-http","kind":"core","criterion":"HTTP","evidence":"Not assessed","status":"unassessed"}]}

def test_required_status(tmp_path):
    report=audit_sources(ledger(),tmp_path,required_statuses=["implemented-unverified"])
    assert report["required_reference_missing"]==1
    assert report["items"][0]["required_reference_missing"]
    assert not report["items"][1]["required_reference_missing"]
    assert audit_sources(ledger(),tmp_path)["required_reference_missing"]==0

def test_invalid_status(tmp_path):
    with pytest.raises(ValueError):audit_sources(ledger(),tmp_path,required_statuses=["invalid"])
