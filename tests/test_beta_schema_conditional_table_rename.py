import pytest
from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_conditional_table_rename_replay_and_collision():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE original (id INTEGER PRIMARY KEY)")
            conn.exec_driver_sql("INSERT INTO original VALUES (7)")
            conn.exec_driver_sql("CREATE VIEW occupied AS SELECT id FROM original")
            schema = Schema(Operations(MigrationContext.configure(conn)))
            with pytest.raises(ValueError, match="Destination table"):
                schema.rename_if_exists("original", "occupied")
            with pytest.raises(ValueError, match="must differ"):
                schema.rename_if_exists("original", "original")
            assert schema.rename_if_exists("original", "renamed")
            assert not schema.rename_if_exists("original", "renamed")
            assert conn.exec_driver_sql("SELECT id FROM renamed").scalar_one() == 7
            assert not schema.rename_if_exists("occupied", "other")
    finally:
        engine.dispose()
