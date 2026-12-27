import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from parity_source_evidence import audit_sources

def test_loop_and_valid_reference(tmp_path):
    source=tmp_path/"src"
    source.mkdir()
    (source/"loop.py").symlink_to("loop.py")
    (source/"valid.py").write_text("pass")
    ledger={"schema_version":1,"target":"Laravel","items":[{"id":"core-http.a","group":"core-http","kind":"core","criterion":"HTTP","status":"gap","evidence":"src/loop.py and src/valid.py and src/missing.py"}]}
    report=audit_sources(ledger,tmp_path)
    assert report["items"][0]["missing"]==["src/loop.py","src/missing.py"]
    assert report["missing_criteria"]==1
