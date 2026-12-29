from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_index_checks_and_conditional_drop_preserve_views():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE records (id INTEGER PRIMARY KEY, code TEXT)")
            conn.exec_driver_sql("CREATE INDEX ix_code ON records(code)")
            conn.exec_driver_sql("CREATE VIEW record_view AS SELECT code FROM records")
            schema = Schema(Operations(MigrationContext.configure(conn)))
            assert not schema.has_index("record_view", "ix_code")
            assert not schema.drop_index_if_exists("record_view", "ix_code")
            assert not schema.drop_index_if_exists("absent", "ix_code")
            assert schema.has_index("records", "ix_code")
            assert schema.drop_index_if_exists("records", "ix_code")
            assert not schema.drop_index_if_exists("records", "ix_code")
            assert "record_view" in schema.views()
    finally:
        engine.dispose()
