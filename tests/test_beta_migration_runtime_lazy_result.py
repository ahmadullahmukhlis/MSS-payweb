import pytest
from pyweb.database import Database
from pyweb.migrations import Migrator


@pytest.mark.parametrize("helper", ["def lazy():\n    yield 1", "async def lazy():\n    yield 1"])
def test_wrapped_lazy_upgrade_does_not_update_migration_ledger(tmp_path, helper):
    (tmp_path / "0001_lazy.py").write_text(
        helper + "\ndef upgrade(op): return lazy()\ndef downgrade(op): pass\n")
    db = Database("sqlite://")
    try:
        migrator = Migrator(db, tmp_path)
        with pytest.raises(ValueError, match="Migration returned a lazy generator"):
            migrator.upgrade()
        assert not migrator.history()
    finally:
        db.dispose()


def test_wrapped_lazy_downgrade_keeps_migration_applied(tmp_path):
    name = "0001_lazy.py"
    (tmp_path / name).write_text(
        "def lazy():\n    yield 1\ndef upgrade(op): pass\ndef downgrade(op): return lazy()\n")
    db = Database("sqlite://")
    try:
        migrator = Migrator(db, tmp_path)
        migrator.upgrade()
        with pytest.raises(ValueError, match="Migration returned a lazy generator"):
            migrator.rollback()
        assert name in migrator.history()
    finally:
        db.dispose()
