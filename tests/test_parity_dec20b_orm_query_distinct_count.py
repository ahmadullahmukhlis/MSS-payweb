import pytest
from sqlalchemy import create_engine, select, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from pyweb.orm_query_distinct_count import distinct_count_by

class Base(DeclarativeBase):
    pass

class Item(Base):
    __tablename__="distinct_items"
    id:Mapped[int]=mapped_column(primary_key=True)
    category:Mapped[str]=mapped_column(String)
    tag:Mapped[str|None]=mapped_column(String,nullable=True)

def test_composite_distinct_count():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([Item(category="a",tag="x"),Item(category="a",tag="x"),Item(category="a",tag="y"),Item(category="b",tag=None)])
        session.flush()
        class Query:
            model=Item
            def _select(self):return select(Item)
        query=Query()
        query.session=session
        assert distinct_count_by(query,["category","tag"])==2
        assert distinct_count_by(query,["category","tag"],include_null=True)==3
        with pytest.raises(ValueError):
            distinct_count_by(query,["category","category"])
