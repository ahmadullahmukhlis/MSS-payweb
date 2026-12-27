from sqlalchemy import create_engine,Table,Column,Integer,MetaData,select
from pyweb.orm_pivot_attach_rows import attachment_insert

def test_attachment_rollback():
    engine=create_engine("sqlite://")
    meta=MetaData()
    t=Table("pivot_attach_rollback",meta,Column("parent",Integer,primary_key=True),Column("child",Integer,primary_key=True))
    try:
        meta.create_all(engine)
        with engine.connect() as c:
            with c.begin() as tx:
                assert attachment_insert(c,t,"parent","child",1,[(2,{})])==1
                tx.rollback()
            assert c.execute(select(t)).all()==[]
    finally:engine.dispose()
