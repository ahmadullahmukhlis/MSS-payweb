import asyncio
from sqlalchemy import ForeignKey, Integer, create_engine
from sqlalchemy.orm import Mapped, mapped_column, relationship, Session
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery
from pyweb.relation_stats import RelationStat

class AsyncRelationParent(Model):
    __tablename__="async_relation_query_parent"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    children:Mapped[list["AsyncRelationChild"]]=relationship()

class AsyncRelationChild(Model):
    __tablename__="async_relation_query_child"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    parent_id:Mapped[int]=mapped_column(ForeignKey("async_relation_query_parent.id"))

class SessionAdapter:
    def __init__(self,session):
        self.sync_session=session
    async def execute(self,statement):
        return self.sync_session.execute(statement)
    async def scalars(self,statement):
        return self.sync_session.scalars(statement)

def test_relationship_queries():
    engine=create_engine("sqlite://")
    try:
        AsyncRelationParent.__table__.create(engine)
        AsyncRelationChild.__table__.create(engine)
        with Session(engine) as s:
            s.add_all([AsyncRelationParent(id=1,children=[AsyncRelationChild(id=1)]),AsyncRelationParent(id=2)])
            s.flush()
            async def run():
                q=AsyncQuery(AsyncRelationParent,SessionAdapter(s))
                for query,expected in [(q.where_has("children"),[1]),(q.where_doesnt_have("children"),[2]),(q.where_related_count("children","=",1),[1]),(q.where_any_related("children"),[1]),(q.where_all_related("children"),[1]),(q.where_no_related("children"),[2])]:
                    assert [r.id for r in await query.order("id").all()]==expected
                assert len((await q.with_related("children").order("id").first()).children)==1
                s.expire_all()
                assert len((await q.with_scoped_related("children",AsyncRelationChild.id==99).order("id").first()).children)==0
                assert await q.related_exists("children")
                rows=await q.order("id").relation_stats(total=RelationStat("children"))
                assert [stats["total"] for _,stats in rows]==[1,0]
            asyncio.run(run())
    finally:engine.dispose()
