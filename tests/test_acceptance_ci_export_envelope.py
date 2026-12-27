import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from parity_ci_evidence import normalize_runs,audit

def test_complete_export():
    assert normalize_runs({"total_count":1,"workflow_runs":[{"id":1}]})==[{"id":1}]

@pytest.mark.parametrize("value",[{"total_count":2,"workflow_runs":[]},{"total_count":True,"workflow_runs":[{}]},{"workflow_runs":[]},None])
def test_incomplete_export(value):
    with pytest.raises(ValueError):normalize_runs(value)

def test_audit_envelope():
    url="https://github.com/a/b/actions/runs/1"
    sha="a"*40
    ledger={"schema_version":1,"target":"Laravel","items":[{"id":"core-http.a","group":"core-http","kind":"core","criterion":"HTTP","evidence":"test","status":"verified","verification":{"commit":sha,"run":url,"checks":"test"}}]}
    assert audit(ledger,"a/b",{"total_count":1,"workflow_runs":[{"id":1,"html_url":url,"head_sha":sha,"status":"completed","conclusion":"success"}]})==[]
