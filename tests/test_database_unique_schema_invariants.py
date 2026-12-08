from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_unique_schema_invariants import missing_unique
def test_invariants():
    db=Database("sqlite://")
    with db.engine.begin() as c:c.execute(text("CREATE TABLE example (id INTEGER PRIMARY KEY, email TEXT UNIQUE, alias TEXT)"))
    assert missing_unique(db,"example",[["id"],["email"],["alias"]])==[["alias"]]
