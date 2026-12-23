
import pytest
from pyweb.database import Database
from pyweb.migrations import Migrator

SOURCE="def upgrade(op):\n    pass\n\ndef downgrade(op):\n    pass\n"

def test_manifest_release(tmp_path):
    db=Database("sqlite://")
    m=Migrator(db,tmp_path)
    first=tmp_path/"001_first.py"
    first.write_text(SOURCE)
    try:
        manifest=m.release_manifest()
        assert m.validate_manifest(manifest)==manifest
        assert len(m.manifest_digest(manifest))==64
        assert m.manifest_diff(manifest,manifest)=={"added":(),"removed":(),"changed":()}
        assert m.verify_manifest(manifest)["valid"]
        assert m.require_manifest(manifest)["valid"]
        assert m.pending_manifest()==manifest
        assert m.manifest_release_report(manifest)["ready"]
        assert m.require_release(manifest)["ready"]
        m.upgrade()
        assert m.pending_manifest()=={}
        first.write_text(SOURCE+"\n# changed\n")
        assert m.applied_source_drift(manifest)==("001_first.py",)
        assert not m.verify_manifest(manifest)["valid"]
        with pytest.raises(ValueError):
            m.require_release(manifest)
        with pytest.raises(ValueError):
            m.validate_manifest({"../bad.py":"a"*64})
    finally:
        db.dispose()
