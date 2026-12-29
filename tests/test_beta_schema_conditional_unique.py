import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_conditional_unique_constraint_creation():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE accounts (id INTEGER PRIMARY KEY, code TEXT, region TEXT)")
            schema = Schema(Operations(MigrationContext.configure(conn)))
            assert schema.add_unique_if_missing("accounts", "uq_code", ["code"])
            assert not schema.add_unique_if_missing("accounts", "uq_code", ["code"])
            with pytest.raises(ValueError, match="definition differs"):
                schema.add_unique_if_missing("accounts", "uq_code", ["region"])
            with pytest.raises(ValueError, match="Unknown constraint column"):
                schema.add_unique_if_missing("accounts", "uq_missing", ["missing"])
            conn.exec_driver_sql("INSERT INTO accounts (code) VALUES ('A')")
            with pytest.raises(IntegrityError):
                conn.exec_driver_sql("INSERT INTO accounts (code) VALUES ('A')")
    finally:
        engine.dispose()
