import pytest
from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_foreign_key_inventory_distinguishes_missing_tables_and_views():
    engine=create_engine("sqlite://")
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE parent (id INTEGER PRIMARY KEY)")
            conn.exec_driver_sql("CREATE TABLE child (id INTEGER PRIMARY KEY, parent_id INTEGER, CONSTRAINT fk_parent FOREIGN KEY(parent_id) REFERENCES parent(id))")
            conn.exec_driver_sql("CREATE VIEW child_view AS SELECT * FROM child")
            schema=Schema(Operations(MigrationContext.configure(conn)))
            assert schema.has_foreign_key("child","fk_parent")
            assert schema.foreign_key_target("child","fk_parent")==("parent",("id",))
            for table in ("absent","child_view"):
                assert not schema.has_foreign_key(table,"fk_parent")
                with pytest.raises(KeyError):
                    schema.foreign_key_target(table,"fk_parent")
            with pytest.raises(KeyError):
                schema.foreign_key_target("child","unknown")
    finally:
        engine.dispose()
