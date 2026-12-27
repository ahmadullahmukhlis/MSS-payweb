from types import SimpleNamespace
from sqlalchemy import select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_query_projection_records import project

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="fetch_projection_preserve"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_fetch_window_preserved():
    class Result:
        def mappings(self):return self
        def all(self):return [{"id":1}]
        def close(self):pass
    def execute(stmt):
        assert stmt._limit_clause.value==11
        assert "FETCH FIRST" in str(stmt)
        return Result()
    q=SimpleNamespace(model=Item,_select=lambda:select(Item).order_by(Item.id).fetch(1),session=SimpleNamespace(execute=execute))
    assert project(q,"id",max_rows=10)==[{"id":1}]
