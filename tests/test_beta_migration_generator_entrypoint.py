import pytest
from pyweb.database import Database
from pyweb.migrations import Migrator


@pytest.mark.parametrize("upgrade", [
    "def upgrade(op):\n    yield op",
    "async def upgrade(op):\n    yield op",
    "class Upgrade:\n    def __call__(self, op):\n        yield op\nupgrade = Upgrade()",
])
def test_generator_migration_never_marks_ledger_applied(tmp_path, upgrade):
    path = tmp_path / "0001_lazy.py"
    path.write_text(upgrade + "\ndef downgrade(op): pass\n")
    db = Database("sqlite://")
    try:
        migrator = Migrator(db, tmp_path)
        with pytest.raises(ValueError, match="synchronous upgrade and downgrade"):
            migrator.upgrade()
        assert migrator.history() == []
    finally:
        db.dispose()
