import pytest
from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_conditional_constraint_removal_is_idempotent_and_type_safe():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE accounts (id INTEGER PRIMARY KEY, code TEXT, CONSTRAINT uq_code UNIQUE (code))")
            schema = Schema(Operations(MigrationContext.configure(conn)))
            assert not schema.drop_constraint_if_exists("absent", "uq_code", kind="unique")
            assert not schema.drop_constraint_if_exists("accounts", "uq_code", kind="check")
            assert schema.drop_constraint_if_exists("accounts", "uq_code", kind="unique")
            assert not schema.drop_constraint_if_exists("accounts", "uq_code", kind="unique")
            conn.exec_driver_sql("INSERT INTO accounts (code) VALUES ('same'), ('same')")
            assert conn.exec_driver_sql("SELECT COUNT(*) FROM accounts").scalar_one() == 2
            with pytest.raises(ValueError, match="Invalid constraint type"):
                schema.drop_constraint_if_exists("accounts", "uq_code", kind="other")
    finally:
        engine.dispose()
