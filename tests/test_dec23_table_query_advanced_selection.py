import pytest
from sqlalchemy import create_engine, MetaData, Table, Column, Integer, String
from sqlalchemy.orm import Session
from pyweb.table_query import TableQuery

def test_table_queries():
    engine = create_engine("sqlite://")
    metadata = MetaData()
    table = Table("dec23_core_query", metadata, Column("id", Integer, primary_key=True), Column("name", String), Column("score", Integer))
    try:
        metadata.create_all(engine)
        with Session(engine) as session:
            session.execute(table.insert(), [{"id":1,"name":"a%","score":2},{"id":2,"name":"ab","score":4},{"id":3,"name":"ab","score":6}])
            q = TableQuery(session, table)
            assert q.where_not("id",1).order_by("id").pluck("id") == [2,3]
            assert q.where_not_in("id",[2,3]).pluck("id") == [1]
            assert q.where_between("score",3,5).pluck("id") == [2]
            assert q.where_compare("score","gt",4).pluck("id") == [3]
            assert q.where_contains("name","%").pluck("id") == [1]
            assert q.where_any_equal({"id":1,"score":6}).order_by("id").pluck("id") == [1,3]
            assert q.select("name").distinct().count() == 2
            assert q.order_by("id").reorder("score",descending=True).pluck("id") == [3,2,1]
            assert q.limit(0).pluck("id") == []
            assert q.exists() and not q.limit(0).exists()
            with pytest.raises(ValueError):
                q.where_compare("id","unsafe",1)
            with pytest.raises(ValueError):
                q.where_any_equal({})
    finally:
        engine.dispose()
