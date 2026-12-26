from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
from pyweb.orm_query_range_filters import range_overlap_filter

def test_exclusive_overlap():
    engine=create_engine("sqlite://")
    meta=MetaData()
    table=Table("intervals",meta,Column("id",Integer,primary_key=True),Column("start",Integer),Column("end",Integer))
    with engine.begin() as conn:
        meta.create_all(conn)
        conn.execute(table.insert(),[{"id":1,"start":0,"end":5},{"id":2,"start":5,"end":8},{"id":3,"start":10,"end":None},{"id":4,"start":3,"end":None}])
        stmt=select(table.c.id).order_by(table.c.id)
        assert conn.scalars(range_overlap_filter(stmt,table.c.start,table.c.end,5,10)).all()==[1,2,3,4]
        assert conn.scalars(range_overlap_filter(stmt,table.c.start,table.c.end,5,10,inclusive_lower=False,inclusive_upper=False)).all()==[2,4]
    engine.dispose()
