import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from parity_ci_evidence import audit

URL="https://github.com/owner/repo/actions/runs/1"
SHA="a"*40
def ledger():
    return {"schema_version":1,"target":"Laravel","items":[{"id":"core-http.a","group":"core-http","kind":"core","criterion":"HTTP","evidence":"test","status":"verified","verification":{"commit":SHA,"run":URL,"checks":"test"}}]}
def run(**changes):
    return {"id":1,"html_url":URL,"head_sha":SHA,"status":"completed","conclusion":"success",**changes}
def test_success():
    assert audit(ledger(),"owner/repo",[run()])==[]
@pytest.mark.parametrize("changes",[{"head_sha":"b"*40},{"conclusion":"failure"},{"status":"queued"},{"html_url":"https://github.com/other/repo/actions/runs/1"}])
def test_invalid_run(changes):
    assert audit(ledger(),"owner/repo",[run(**changes)])
def test_missing_duplicate():
    assert audit(ledger(),"owner/repo",[])
    with pytest.raises(ValueError):audit(ledger(),"owner/repo",[run(),run()])
