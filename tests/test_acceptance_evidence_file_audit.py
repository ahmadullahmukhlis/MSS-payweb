import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from parity_source_evidence import audit_sources

def ledger(evidence):
    return {"schema_version":1,"target":"Laravel","items":[{"id":"core-http.a","group":"core-http","kind":"core","criterion":"HTTP","evidence":evidence,"status":"gap"}]}

def test_present_missing_and_deduplicated(tmp_path):
    (tmp_path/"src").mkdir()
    (tmp_path/"src/a.py").write_text("pass")
    report=audit_sources(ledger("src/a.py, src/a.py and tests/missing.py"),tmp_path)
    assert report["missing_criteria"]==1
    assert report["items"][0]["references"]==["src/a.py","tests/missing.py"]
    assert report["items"][0]["missing"]==["tests/missing.py"]

def test_prose_not_verification(tmp_path):
    assert audit_sources(ledger("PR #123"),tmp_path)["no_explicit_reference"]==1

def test_outside_symlink(tmp_path):
    root=tmp_path/"root"
    (root/"src").mkdir(parents=True)
    outside=tmp_path/"outside.py"
    outside.write_text("pass")
    (root/"src/link.py").symlink_to(outside)
    assert audit_sources(ledger("src/link.py"),root)["missing_criteria"]==1
