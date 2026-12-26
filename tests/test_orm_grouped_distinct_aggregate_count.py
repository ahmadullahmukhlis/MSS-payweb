from sqlalchemy import create_engine,MetaData,Table,Column,Integer,String,select
from sqlalchemy.orm import Session
from pyweb.orm_query_aggregate_columns import aggregate_summary,aggregate_grouped_rows

def test_distinct_counts():
    engine=create_engine("sqlite://")
    metadata=MetaData()
    items=Table("distinct_items",metadata,Column("category",String),Column("value",Integer))
    metadata.create_all(engine)
    with Session(engine) as session:
        session.execute(items.insert(),[{"category":"a","value":1},{"category":"a","value":1},{"category":"a","value":None},{"category":"b","value":2}])
        stmt=select(items)
        fields={"unique_values":("value","count_distinct"),"values":("value","count")}
        assert aggregate_summary(session,stmt,fields)=={"unique_values":2,"values":3}
        rows=aggregate_grouped_rows(session,stmt,["category"],fields)
        assert {r["category"]:r["unique_values"] for r in rows}=={"a":1,"b":1}
    engine.dispose()
