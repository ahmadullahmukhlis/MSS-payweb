import hashlib
import pytest
from pyweb.migrations import Migrator
from pyweb.migration_sql_preview import preview_migrations, preview_sql

MIGRATION = '''from sqlalchemy import Column, Integer
def upgrade(op):
    op.create_table("preview_example", Column("id", Integer, primary_key=True))
def downgrade(op):
    op.drop_table("preview_example")
'''


@pytest.fixture
def migrator(tmp_path):
    (tmp_path / "001_example.py").write_text(MIGRATION)
    # A database connection is deliberately unavailable.
    return Migrator(None, root=tmp_path)


@pytest.mark.parametrize("dialect", ["sqlite", "postgresql", "mysql"])
def test_offline_dialects(migrator, dialect):
    result = preview_migrations(migrator, ["001_example.py"], dialect=dialect)
    assert len(result) == 1
    assert "CREATE TABLE" in result[0].sql
    assert "preview_example" in result[0].sql
    assert result[0].source_sha256 == hashlib.sha256(MIGRATION.encode()).hexdigest()


def test_downgrade(migrator):
    sql = preview_sql(migrator, ["001_example.py"], dialect="sqlite", direction="downgrade")
    assert "DROP TABLE" in sql


def test_manifest_and_budgets(migrator):
    digest = hashlib.sha256(MIGRATION.encode()).hexdigest()
    assert preview_migrations(migrator, ["001_example.py"], dialect="sqlite",
                              expected={"001_example.py":digest})
    with pytest.raises(ValueError, match="drift"):
        preview_migrations(migrator, ["001_example.py"], dialect="sqlite",
                           expected={"001_example.py":"0"*64})
    with pytest.raises(ValueError):
        preview_migrations(migrator, ["001_example.py"], dialect="sqlite", max_sql_bytes=4)
    with pytest.raises(ValueError):
        preview_migrations(migrator, ["001_example.py"], dialect="sqlite", max_source_bytes=5)


@pytest.mark.parametrize("names", [["../001_example.py"], ["001_example.py"]*2])
def test_reject_invalid_names(migrator, names):
    with pytest.raises(ValueError):
        preview_migrations(migrator, names, dialect="sqlite")


def test_order_and_no_partial_result(migrator):
    (migrator.root / "002_example.py").write_text(MIGRATION.replace("preview_example", "second"))
    rows = preview_migrations(migrator, ["002_example.py","001_example.py"], dialect="sqlite")
    assert "second" in rows[0].sql
    assert "preview_example" in rows[1].sql
    (migrator.root / "003_bad.py").write_text("def upgrade(op): pass")
    with pytest.raises(ValueError):
        preview_migrations(migrator, ["001_example.py","003_bad.py"], dialect="sqlite")
