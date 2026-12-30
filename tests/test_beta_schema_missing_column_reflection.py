import pytest
from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_column_metadata_uses_consistent_missing_column_errors():
    engine=create_engine("sqlite://")
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE records (id INTEGER PRIMARY KEY, name TEXT)")
            conn.exec_driver_sql("CREATE VIEW record_view AS SELECT id FROM records")
            schema=Schema(Operations(MigrationContext.configure(conn)))
            for method in (schema.column_type,schema.column_definition):
                for table in ("absent","records","record_view"):
                    with pytest.raises(KeyError):
                        method(table,"missing")
                assert method("records","id")
                assert method("record_view","id")
    finally:engine.dispose()
