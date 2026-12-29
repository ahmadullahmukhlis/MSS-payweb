import hashlib

import pytest

from pyweb.database import Database
from pyweb.migrations import Migrator


def test_preflight_validates_the_same_bytes_it_hashes(tmp_path, monkeypatch):
    valid = b"def upgrade(op): pass\ndef downgrade(op): pass\n"
    invalid = b"def upgrade(op): pass\n"
    (tmp_path / "0001_example.py").write_bytes(valid)
    db = Database("sqlite://")
    migrator = Migrator(db, tmp_path)
    calls = []
    def source(name, *, maximum):
        calls.append(name)
        return invalid if len(calls) == 1 else valid

    monkeypatch.setattr(migrator, "migration_source", source)
    try:
        report = migrator.migration_preflight()
        assert calls == ["0001_example.py"]
        assert report["digests"] == {"0001_example.py": hashlib.sha256(invalid).hexdigest()}
        assert report["invalid"] == ("0001_example.py",)
        assert report["ready"] is False
    finally:
        db.dispose()


def test_empty_inventory_still_validates_source_budget(tmp_path):
    db = Database("sqlite://")
    try:
        with pytest.raises(ValueError, match="Invalid source budget"):
            Migrator(db, tmp_path).migration_preflight(maximum=0)
    finally:
        db.dispose()
