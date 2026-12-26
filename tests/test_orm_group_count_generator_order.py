from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
from sqlalchemy.orm import Session
from pyweb.orm_query_group_counts import group_count_page

def test_generator_group_order():
    engine=create_engine("sqlite://")
    meta=MetaData()
    items=Table("generator_groups",meta,Column("category",Integer))
    meta.create_all(engine)
    with Session(engine) as session:
        session.execute(items.insert(),[{"category":3},{"category":1},{"category":2}])
        page=group_count_page(session,select(items),iter(["category"]),limit=2)
        assert page=={"rows":({"category":1,"row_count":1},{"category":2,"row_count":1}),"more":True}
    engine.dispose()
