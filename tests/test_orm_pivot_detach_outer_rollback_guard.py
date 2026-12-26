from sqlalchemy import create_engine,Table,Column,Integer,MetaData,select
from pyweb.orm_pivot_detach_rows import detachment_atomic

def test_sync_outer_rollback():
    engine=create_engine("sqlite://")
    meta=MetaData()
    t=Table("pivot_detach_rollback",meta,Column("parent",Integer,primary_key=True),Column("child",Integer,primary_key=True))
    try:
        with engine.begin() as c:
            meta.create_all(c)
            c.execute(t.insert().values(parent=1,child=2))
        with engine.connect() as c:
            with c.begin() as tx:
                assert detachment_atomic(c,t,"parent","child",1,[2])==1
                tx.rollback()
            assert c.execute(select(t)).all()==[(1,2)]
    finally:engine.dispose()
