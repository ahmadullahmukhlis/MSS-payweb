import pytest
from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_create_index_if_missing_checks_existing_definition():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as connection:
            schema = Schema(Operations(MigrationContext.configure(connection)))
            schema.create("records", lambda b: (b.id(), b.string("name")))
            assert schema.create_index_if_missing("records", "ix_name", ["name"])
            assert not schema.create_index_if_missing("records", "ix_name", ["name"])
            assert schema.index_columns("records", "ix_name") == ("name",)
            for columns, unique in ((["id"], False), (["name"], True)):
                with pytest.raises(ValueError, match="definition differs"):
                    schema.create_index_if_missing("records", "ix_name", columns, unique=unique)
            with pytest.raises(ValueError, match="Unknown index column"):
                schema.create_index_if_missing("records", "ix_bad", ["missing"])
    finally:
        engine.dispose()
