import pytest
from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_partial_index_is_not_equivalent_to_unconditional_index():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE records (id INTEGER PRIMARY KEY, active INTEGER)")
            conn.exec_driver_sql("CREATE INDEX ix_active ON records(active) WHERE active = 1")
            schema = Schema(Operations(MigrationContext.configure(conn)))
            with pytest.raises(ValueError, match="Existing index definition differs"):
                schema.create_index_if_missing("records", "ix_active", ["active"])
            assert schema.create_index_if_missing("records", "ix_full", ["active"])
            assert not schema.create_index_if_missing("records", "ix_full", ["active"])
    finally:
        engine.dispose()
