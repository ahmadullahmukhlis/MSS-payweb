import pytest
from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_missing_column_inventory_and_conditional_ddl():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as connection:
            schema = Schema(Operations(MigrationContext.configure(connection)))
            assert schema.missing_columns("absent", ["id", "name"]) == ("id", "name")
            assert not schema.drop_column_if_exists("absent", "name")
            with pytest.raises(ValueError):
                schema.drop_column_if_exists("absent", "bad name")
            with pytest.raises(ValueError, match="Table does not exist"):
                schema.add_if_missing("absent", "name", lambda b: b.string("name"))
            schema.create("present", lambda b: b.id())
            assert schema.missing_columns("present", ["id", "name"]) == ("name",)
            assert schema.add_if_missing("present", "name", lambda b: b.string("name").nullable())
            assert not schema.add_if_missing("present", "name", lambda b: b.string("name"))
            assert schema.missing_columns("present", ["id", "name"]) == ()
    finally:
        engine.dispose()
