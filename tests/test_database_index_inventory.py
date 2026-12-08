from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_index_inventory import index_inventory

def test_inventory():
    db=Database("sqlite://")
    with db.engine.begin() as c:
        c.execute(text("CREATE TABLE inventory_test (id INTEGER, email TEXT)"))
        c.execute(text("CREATE UNIQUE INDEX inventory_email ON inventory_test (email)"))
    assert index_inventory(db,"inventory_test")==[{"name":"inventory_email","columns":["email"],"unique":True}]
