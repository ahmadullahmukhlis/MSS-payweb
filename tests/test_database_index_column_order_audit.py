from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_index_column_order_audit import missing_indexes
def test_indexes():
    db=Database("sqlite://")
    with db.engine.begin() as c:
        c.execute(text("create table items (a integer, b integer)"))
        c.execute(text("create index ix_items on items (a,b)"))
    assert missing_indexes(db,"items",[("a","b"),("b","a")])==[("b","a")]
