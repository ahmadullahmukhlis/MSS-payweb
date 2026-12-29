import asyncio
import os
import pytest
from sqlalchemy import Column,Integer,String,Table,MetaData,event
from sqlalchemy.ext.asyncio import create_async_engine
from pyweb.database import Database
from pyweb.orm_relation_batch_fetch import (
    composite_related_top,composite_related_authorized,composite_related_top_async,
)

table=Table("beta_composite_children",MetaData(),
    Column("id",Integer,primary_key=True),Column("tenant",Integer,nullable=False),
    Column("parent",Integer,nullable=False),Column("score",Integer),
    Column("label",String(80)),Column("active",Integer))
rows=[
    dict(id=1,tenant=1,parent=7,score=10,label="first",active=1),
    dict(id=2,tenant=1,parent=7,score=10,label="second",active=1),
    dict(id=3,tenant=1,parent=7,score=None,label="null",active=1),
    dict(id=4,tenant=2,parent=7,score=99,label="other",active=1),
    dict(id=5,tenant=1,parent=7,score=100,label="inactive",active=0),
]
OPTIONS=dict(columns=["tenant","parent","id","label"],order_fields=["score"],
    predicates=[table.c.active==1],per_parent=2)

@pytest.fixture
def connection():
    db=Database(os.environ.get("MSS_ORM_TEST_DATABASE","sqlite://"))
    from sqlalchemy import inspect
    created=False
    try:
        if inspect(db.engine).has_table(table.name):
            pytest.fail("Dedicated empty acceptance database required")
        table.create(db.engine)
        created=True
        with db.engine.begin() as conn:conn.execute(table.insert(),rows)
        with db.engine.connect() as conn:yield conn
    finally:
        if created:table.drop(db.engine)
        db.dispose()


def test_partition_ties_scope_and_empty_parents(connection):
    result=composite_related_top(connection,table,["tenant","parent"],
        [(1,7),(2,7),(3,7)],batch_size=1,**OPTIONS)
    assert [r["id"] for r in result[(1,7)]]==[2,1]
    assert [r["id"] for r in result[(2,7)]]==[4]
    assert result[(3,7)]==()
    assert set(result[(1,7)][0])==set(OPTIONS["columns"])


def test_nulls_last_in_both_directions(connection):
    for descending,expected in [(True,[2,1,3]),(False,[1,2,3])]:
        result=composite_related_top(connection,table,["tenant","parent"],[(1,7)],
            **{**OPTIONS,"per_parent":3,"descending":descending})
        assert [r["id"] for r in result[(1,7)]]==expected


def test_global_row_budget(connection):
    with pytest.raises(ValueError,match="row budget"):
        composite_related_top(connection,table,["tenant","parent"],[(1,7),(2,7)],
            batch_size=1,max_rows=2,**OPTIONS)


@pytest.mark.parametrize("identities",[[(1,7),(1,7)],[(1,None)],[(1,)],[(True,7)]])
def test_invalid_identity(connection,identities):
    with pytest.raises(ValueError):
        composite_related_top(connection,table,["tenant","parent"],identities,**OPTIONS)


def test_authorize_before_query(connection):
    class NoSQL:
        def execute(self,*args):pytest.fail("SQL executed before authorization")
    with pytest.raises(PermissionError):
        composite_related_authorized(NoSQL(),table,["tenant","parent"],[(1,7),(2,7)],
            actor="admin",authorize=lambda actor,key:key[0]==1,**OPTIONS)
    result=composite_related_authorized(connection,table,["tenant","parent"],[(1,7)],
        actor="admin",authorize=lambda *_:True,**OPTIONS)
    assert len(result[(1,7)])==2


def test_async_composite_relationship_loading():
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as conn:
                await conn.run_sync(table.create)
                await conn.execute(table.insert(),rows)
                result=await composite_related_top_async(conn,table,["tenant","parent"],
                    [(1,7),(2,7)],**OPTIONS)
                assert [r["id"] for r in result[(1,7)]]==[2,1]
                assert len(result[(2,7)])==1
        finally:await engine.dispose()
    asyncio.run(run())
