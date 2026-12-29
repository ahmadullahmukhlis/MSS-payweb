import pytest
from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_conditional_constraints_and_indexes_reject_view_targets():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE records (id INTEGER PRIMARY KEY, code TEXT)")
            conn.exec_driver_sql("CREATE VIEW record_view AS SELECT id, code FROM records")
            schema = Schema(Operations(MigrationContext.configure(conn)))
            for method in (schema.create_index_if_missing, schema.add_unique_if_missing):
                with pytest.raises(ValueError, match="Table does not exist"):
                    method("record_view", "idx_code", ["code"])
            assert schema.create_index_if_missing("records", "idx_code", ["code"])
            assert not schema.create_index_if_missing("records", "idx_code", ["code"])
            assert "record_view" in schema.views()
    finally:
        engine.dispose()
