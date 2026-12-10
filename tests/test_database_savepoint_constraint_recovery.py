from sqlalchemy import MetaData,Table,Column,Integer,select
from pyweb.database import Database
from pyweb.database_savepoint_constraint_recovery import attempt_insert
def test_recovery():
    db=Database("sqlite://")
    m=MetaData()
    t=Table("items",m,Column("id",Integer,primary_key=True))
    m.create_all(db.engine)
    with db.transaction() as s:
        s.execute(t.insert().values(id=1))
        assert attempt_insert(s,lambda tx:tx.execute(t.insert().values(id=1)))==(False,None)
        assert attempt_insert(s,lambda tx:tx.execute(t.insert().values(id=2)))[0]
    with db.transaction() as s:assert list(s.scalars(select(t.c.id).order_by(t.c.id)))==[1,2]
