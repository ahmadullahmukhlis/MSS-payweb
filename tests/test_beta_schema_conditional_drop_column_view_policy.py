from sqlalchemy import create_engine
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.schema import Schema


def test_conditional_drop_column_does_not_modify_views():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE records (id INTEGER PRIMARY KEY, note TEXT)")
            conn.exec_driver_sql("CREATE VIEW record_view AS SELECT id FROM records")
            schema = Schema(Operations(MigrationContext.configure(conn)))
            assert not schema.drop_column_if_exists("record_view", "id")
            assert not schema.drop_column_if_exists("absent", "note")
            assert schema.drop_column_if_exists("records", "note")
            assert not schema.drop_column_if_exists("records", "note")
            assert schema.columns("records") == ("id",)
            assert "record_view" in schema.views()
    finally:
        engine.dispose()
