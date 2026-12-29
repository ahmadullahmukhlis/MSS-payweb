import pytest
from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_conditional_table_operations_preserve_views():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE records (id INTEGER PRIMARY KEY)")
            conn.exec_driver_sql("CREATE VIEW record_view AS SELECT id FROM records")
            schema = Schema(Operations(MigrationContext.configure(conn)))
            schema.drop_if_exists("record_view")
            assert "record_view" in schema.views()
            with pytest.raises(ValueError, match="non-table object"):
                schema.create_if_missing("record_view", lambda table: table.id())
            assert not schema.create_if_missing("records", lambda table: table.id())
            schema.drop_if_exists("records")
            assert "records" not in schema.tables()
            schema.drop_if_exists("records")
    finally:
        engine.dispose()
