import pytest
from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_conditional_rename_preserves_data_and_rejects_collisions():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE records (id INTEGER PRIMARY KEY, old_name TEXT)")
            conn.exec_driver_sql("INSERT INTO records VALUES (1, 'Ada')")
            schema = Schema(Operations(MigrationContext.configure(conn)))
            assert not schema.rename_column_if_exists("absent", "old_name", "new_name")
            with pytest.raises(ValueError, match="Destination column"):
                schema.rename_column_if_exists("records", "old_name", "id")
            assert schema.rename_column_if_exists("records", "old_name", "new_name")
            assert not schema.rename_column_if_exists("records", "old_name", "new_name")
            assert conn.exec_driver_sql("SELECT new_name FROM records").scalar_one() == "Ada"
            with pytest.raises(ValueError, match="must differ"):
                schema.rename_column_if_exists("records", "id", "id")
    finally:
        engine.dispose()
