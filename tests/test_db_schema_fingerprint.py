from sqlalchemy import create_engine,text
from pyweb.db_schema_fingerprint import schema_snapshot,fingerprint,changed_tables

def test_drift():
    engine=create_engine("sqlite://")
    with engine.begin() as c:c.execute(text("CREATE TABLE orders (id INTEGER PRIMARY KEY)"))
    before=schema_snapshot(engine,tables=["orders"])
    with engine.begin() as c:c.execute(text("ALTER TABLE orders ADD COLUMN name TEXT"))
    after=schema_snapshot(engine,tables=["orders"])
    assert fingerprint(before)!=fingerprint(after)
    assert changed_tables(before,after)==["orders"]
