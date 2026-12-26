from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
from sqlalchemy.orm import Session
from pyweb.orm_query_null_policy import null_pattern_counts

def test_null_patterns():
    engine=create_engine("sqlite://")
    metadata=MetaData()
    table=Table("null_pattern_items",metadata,Column("a",Integer),Column("b",Integer))
    metadata.create_all(engine)
    with Session(engine) as session:
        session.execute(table.insert(),[{"a":1,"b":2},{"a":1,"b":None},{"a":None,"b":None}])
        stmt=select(table)
        assert null_pattern_counts(session,stmt,table.c,["a","b"])=={"total":3,"complete":1,"partial":1,"empty":1}
        assert null_pattern_counts(session,stmt.where(table.c.a==1),table.c,["a","b"])=={"total":2,"complete":1,"partial":1,"empty":0}
    engine.dispose()
