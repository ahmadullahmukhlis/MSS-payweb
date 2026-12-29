import pytest
from pyweb.database import Database
from pyweb.migrations import Migrator


@pytest.mark.parametrize("upgrade", [
    "def upgrade(): pass",
    "def upgrade(op, required): pass",
    "def upgrade(op, *, required): pass",
    "async def upgrade(op): pass",
    "def upgrade(op): pass\nasync def upgrade(op): pass",
])
def test_preflight_rejects_incompatible_entrypoints(tmp_path, upgrade):
    name = "0001_example.py"
    (tmp_path / name).write_text(upgrade + "\ndef downgrade(op): pass\n")
    db = Database("sqlite://")
    try:
        report = Migrator(db, tmp_path).migration_preflight()
        assert report["invalid"] == (name,)
        assert report["ready"] is False
    finally:
        db.dispose()


def test_preflight_accepts_optional_and_positional_only_arguments(tmp_path):
    (tmp_path / "0001_valid.py").write_text(
        "def upgrade(op, /, extra=None): pass\ndef downgrade(*args, optional=None): pass\n")
    db = Database("sqlite://")
    try:
        assert Migrator(db, tmp_path).migration_preflight()["ready"]
    finally:
        db.dispose()
