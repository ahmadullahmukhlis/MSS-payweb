import pytest

from pyweb.database import Database
from pyweb.migrations import Migrator


def test_migration_plan_refuses_missing_applied_files(tmp_path):
    source = "def upgrade(op): pass\ndef downgrade(op): pass\n"
    first = tmp_path / "0001_first.py"
    first.write_text(source)
    second = tmp_path / "0002_second.py"
    second.write_text(source)
    db = Database("sqlite://")
    try:
        migrator = Migrator(db, tmp_path)
        assert migrator.plan() == [first.name, second.name]
        assert migrator.upgrade(steps=1) == [first.name]
        assert migrator.plan() == [second.name]
        assert migrator.plan(rollback=True) == [first.name]
        with pytest.raises(ValueError, match="Invalid rollback flag"):
            migrator.plan(rollback=1)
        first.unlink()
        assert migrator.missing_applied_files() == (first.name,)
        for rollback in (True, False):
            with pytest.raises(ValueError, match="Applied migration files missing"):
                migrator.plan(rollback=rollback)
        first.write_text(source)
        assert migrator.plan() == [second.name]
        assert migrator.missing_applied_files() == ()
    finally:
        db.dispose()
