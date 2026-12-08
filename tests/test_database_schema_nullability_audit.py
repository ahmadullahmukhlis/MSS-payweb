from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_schema_nullability_audit import nullability_mismatches
def test_nullability():
    db=Database("sqlite://")
    with db.engine.begin() as c:c.execute(text("CREATE TABLE example (name TEXT NOT NULL, alias TEXT)"))
    assert nullability_mismatches(db,"example",{"name":False,"alias":False})=={"alias":{"expected":False,"actual":True}}
