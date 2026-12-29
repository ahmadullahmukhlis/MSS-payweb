import pytest
from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_conditional_column_mutations_do_not_treat_views_as_tables():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE records (id INTEGER PRIMARY KEY)")
            conn.exec_driver_sql("CREATE VIEW record_view AS SELECT id FROM records")
            schema = Schema(Operations(MigrationContext.configure(conn)))
            assert not schema.rename_column_if_exists("record_view", "id", "other")
            with pytest.raises(ValueError, match="Table does not exist"):
                schema.add_if_missing("record_view", "id", lambda b: b.integer("id"))
            assert schema.add_if_missing("records", "note", lambda b: b.string("note").nullable())
            assert not schema.add_if_missing("records", "note", lambda b: b.string("note").nullable())
            assert "record_view" in schema.views()
    finally:
        engine.dispose()
