from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_foreign_key_schema_contract import missing_foreign_keys
def test_fk():
    db=Database("sqlite://")
    with db.engine.begin() as c:
        c.execute(text("CREATE TABLE parents (id INTEGER PRIMARY KEY)"))
        c.execute(text("CREATE TABLE children (id INTEGER PRIMARY KEY, parent_id INTEGER REFERENCES parents(id), other_id INTEGER)"))
    assert missing_foreign_keys(db,"children",[(["parent_id"],"parents",["id"]),(["other_id"],"parents",["id"])])==[(("other_id",),"parents",("id",))]
