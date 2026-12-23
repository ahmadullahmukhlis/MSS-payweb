import hashlib
import pytest
from pyweb.database import Database
from pyweb.migrations import Migrator


def test_source_preflight(tmp_path):
    source = b"def upgrade(op): pass\ndef downgrade(op): pass\n"
    (tmp_path / "001_valid.py").write_bytes(source)
    (tmp_path / "002_invalid.py").write_text("def upgrade(:")
    db = Database("sqlite://")
    try:
        migrator = Migrator(db, tmp_path)
        assert migrator.migration_exists("001_valid.py")
        assert not migrator.migration_exists("../001_valid.py")
        assert migrator.migration_path("001_valid.py") == tmp_path / "001_valid.py"
        assert migrator.migration_source("001_valid.py") == source
        assert migrator.migration_digest("001_valid.py") == hashlib.sha256(source).hexdigest()
        assert migrator.migration_syntax_valid("001_valid.py")
        assert not migrator.migration_syntax_valid("002_invalid.py")
        assert migrator.migration_entrypoints("001_valid.py") == ("upgrade", "downgrade")
        assert set(migrator.migration_source_inventory()) == {"001_valid.py", "002_invalid.py"}
        assert migrator.ledger_consistent()
        assert migrator.ledger_snapshot()["pending"] == ("001_valid.py", "002_invalid.py")
        result = migrator.migration_preflight()
        assert not result["ready"]
        assert result["invalid"] == ("002_invalid.py",)
        with pytest.raises(KeyError):
            migrator.migration_path("../001_valid.py")
        with pytest.raises(ValueError):
            migrator.migration_source("001_valid.py", maximum=1)
        with pytest.raises(ValueError):
            migrator.migration_source_inventory(maximum_files=1)
    finally:
        db.engine.dispose()
