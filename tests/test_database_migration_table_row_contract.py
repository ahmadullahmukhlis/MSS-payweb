import pytest
from sqlalchemy import MetaData,Table,Column,Integer
from pyweb.database import Database
from pyweb.database_migration_table_row_contract import verify_row_count
def test_count():
    db=Database("sqlite://")
    m=MetaData()
    t=Table("items",m,Column("id",Integer,primary_key=True))
    m.create_all(db.engine)
    with db.transaction() as s:
        s.execute(t.insert().values(id=1))
        assert verify_row_count(s,t,minimum=1,maximum=1)==1
        with pytest.raises(RuntimeError):verify_row_count(s,t,minimum=2)
