from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
from pyweb.orm_query_filter_operators import filter_query_policy
import pytest
def test_null_safe_filters():
    engine=create_engine("sqlite://")
    meta=MetaData()
    t=Table("null_safe_filters",meta,Column("id",Integer,primary_key=True),Column("v",Integer))
    try:
        with engine.begin() as c:
            meta.create_all(c)
            c.execute(t.insert(),[{"id":1,"v":None},{"id":2,"v":1},{"id":3,"v":2}])
            q=select(t.c.id).order_by(t.c.id)
            policy={"v":["null_safe_eq","null_safe_ne"]}
            assert c.scalars(filter_query_policy(q,t.c,[("v","null_safe_eq",None)],policy)).all()==[1]
            assert c.scalars(filter_query_policy(q,t.c,[("v","null_safe_ne",1)],policy)).all()==[1,3]
            with pytest.raises(PermissionError):filter_query_policy(q,t.c,[("v","null_safe_ne",1)],{"v":["eq"]})
    finally:engine.dispose()
