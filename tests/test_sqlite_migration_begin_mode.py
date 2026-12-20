from sqlalchemy import event, inspect, text
import pytest

from pyweb.database import Database
from pyweb.migrations import Migrator


def test_sqlite_migration_uses_single_immediate_begin(tmp_path):
    db = Database("sqlite:///" + str(tmp_path / "app.sqlite3"))
    statements = []
    @event.listens_for(db.engine, "before_cursor_execute")
    def record(conn, cursor, statement, parameters, context, executemany):
        if statement.startswith("BEGIN"):
            statements.append(statement)
    migrator = Migrator(db, tmp_path)
    assert migrator.status() == []
    assert statements == ["BEGIN IMMEDIATE"]
    with db.engine.begin() as connection:
        connection.execute(text("SELECT 1"))
    assert statements == ["BEGIN IMMEDIATE", "BEGIN"]


def test_sqlite_upgrade_and_rollback(tmp_path):
    db = Database("sqlite:///" + str(tmp_path / "app.sqlite3"))
    root = tmp_path / "migrations"
    root.mkdir()
    name = "001_create_items.py"
    (root / name).write_text(
        "import sqlalchemy as sa\n"
        "def upgrade(op):\n"
        "    op.create_table('items', sa.Column('id', sa.Integer, primary_key=True))\n"
        "def downgrade(op):\n"
        "    op.drop_table('items')\n"
    )
    migrator = Migrator(db, root)
    assert migrator.upgrade() == [name]
    assert migrator.upgrade() == []
    assert migrator.history() == [name]
    assert inspect(db.engine).has_table("items")
    assert migrator.rollback_steps() == [name]
    assert not inspect(db.engine).has_table("items")
    assert migrator.history() == []


def test_failed_migration_rolls_back_schema(tmp_path):
    db = Database("sqlite:///" + str(tmp_path / "app.sqlite3"))
    root = tmp_path / "migrations"
    root.mkdir()
    (root / "001_failure.py").write_text(
        "import sqlalchemy as sa\n"
        "def upgrade(op):\n"
        "    op.create_table('failed_items', sa.Column('id', sa.Integer, primary_key=True))\n"
        "    raise RuntimeError('failure')\n"
        "def downgrade(op):\n"
        "    op.drop_table('failed_items')\n"
    )
    migrator = Migrator(db, root)
    with pytest.raises(RuntimeError, match="failure"):
        migrator.upgrade()
    assert not inspect(db.engine).has_table("failed_items")
    assert migrator.history() == []
