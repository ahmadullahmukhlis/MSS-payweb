import pytest
from pyweb.database import Database
from pyweb.migrations import Migrator


@pytest.mark.parametrize("body", ["    yield op", "    if False:\n        yield from []"])
def test_static_preflight_rejects_generator_entrypoints(tmp_path, body):
    (tmp_path / "0001_lazy.py").write_text("def upgrade(op):\n" + body + "\ndef downgrade(op): pass\n")
    db = Database("sqlite://")
    try:
        report = Migrator(db, tmp_path).migration_preflight()
        assert not report["ready"]
        assert report["invalid"] == ("0001_lazy.py",)
    finally:
        db.dispose()


def test_nested_generator_does_not_make_migration_lazy(tmp_path):
    (tmp_path / "0001_valid.py").write_text(
        "def upgrade(op):\n    def helper():\n        yield op\n    list(helper())\ndef downgrade(op): pass\n")
    db = Database("sqlite://")
    try:
        assert Migrator(db, tmp_path).migration_preflight()["ready"]
    finally:
        db.dispose()
