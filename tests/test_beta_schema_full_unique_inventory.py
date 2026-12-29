from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_unique_groups_exclude_partial_indexes():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE records (id INTEGER PRIMARY KEY, code TEXT, email TEXT, active INTEGER)")
            conn.exec_driver_sql("CREATE UNIQUE INDEX uq_active_code ON records(code) WHERE active = 1")
            conn.exec_driver_sql("CREATE UNIQUE INDEX uq_email ON records(email)")
            schema = Schema(Operations(MigrationContext.configure(conn)))
            assert schema.unique_column_groups("records") == (("email",),)
            assert "uq_active_code" in schema.index_names("records")
    finally:
        engine.dispose()
