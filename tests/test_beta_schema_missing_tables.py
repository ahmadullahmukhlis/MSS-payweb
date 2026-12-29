from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine
import pytest

from pyweb.schema import Schema


def test_schema_existence_checks_on_absent_table():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as connection:
            schema = Schema(Operations(MigrationContext.configure(connection)))
            assert not schema.has_column("missing", "id")
            assert not schema.has_columns("missing", ["id"])
            assert not schema.has_index("missing", "ix_missing")
            assert not schema.has_foreign_key("missing", "fk_missing")
            assert not schema.drop_index_if_exists("missing", "ix_missing")
            with pytest.raises(ValueError):
                schema.has_column("missing", "invalid name")
            connection.exec_driver_sql("CREATE TABLE present (id INTEGER PRIMARY KEY)")
            connection.exec_driver_sql("CREATE INDEX ix_present ON present(id)")
            assert schema.has_column("present", "id")
            assert schema.has_columns("present", ["id"])
            assert schema.has_index("present", "ix_present")
            assert schema.drop_index_if_exists("present", "ix_present")
            assert not schema.has_index("present", "ix_present")
    finally:
        engine.dispose()
