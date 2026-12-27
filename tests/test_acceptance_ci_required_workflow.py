import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from parity_ci_evidence import audit

def test_approved_workflows():
    url="https://github.com/a/b/actions/runs/1"
    sha="a"*40
    ledger={"schema_version":1,"target":"Laravel","items":[{"id":"core-http.a","group":"core-http","kind":"core","criterion":"HTTP","evidence":"test","status":"verified","verification":{"commit":sha,"run":url,"checks":"test"}}]}
    run={"id":1,"html_url":url,"head_sha":sha,"status":"completed","conclusion":"success","path":".github/workflows/publish.yml"}
    assert audit(ledger,"a/b",[run],workflow_paths=[".github/workflows/acceptance.yml"])[0]["reason"]=="Workflow not approved"
    assert audit(ledger,"a/b",[run],workflow_paths=[".github/workflows/publish.yml"])==[]
    assert audit(ledger,"a/b",[run])==[]
    with pytest.raises(ValueError):audit(ledger,"a/b",[run],workflow_paths=["../test.yml"])
