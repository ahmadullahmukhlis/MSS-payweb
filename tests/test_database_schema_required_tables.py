import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_schema_required_tables import SchemaContract

def test_contract():
    db=Database("sqlite://")
    contract=SchemaContract({"accounts":["id","email"]})
    assert contract.check(db)=={"accounts":{"missing_table":True}}
    with db.engine.begin() as conn:conn.execute(text("CREATE TABLE accounts (id INTEGER)"))
    assert contract.check(db)=={"accounts":{"missing_columns":["email"]}}
    with pytest.raises(RuntimeError):contract.require(db)
    with db.engine.begin() as conn:conn.execute(text("ALTER TABLE accounts ADD COLUMN email TEXT"))
    contract.require(db)
