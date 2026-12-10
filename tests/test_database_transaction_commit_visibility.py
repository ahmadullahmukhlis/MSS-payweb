from sqlalchemy import MetaData,Table,Column,Integer,select
from pyweb.database import Database
from pyweb.database_transaction_commit_visibility import verify_commit_visibility
def test_visibility(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"test.db"))
    m=MetaData()
    t=Table("items",m,Column("id",Integer,primary_key=True))
    m.create_all(db.engine)
    assert verify_commit_visibility(db,lambda s:s.execute(t.insert().values(id=1)),lambda s:s.scalar(select(t.c.id)),expected=1)==1
