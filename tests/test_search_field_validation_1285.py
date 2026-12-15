import pytest
from sqlalchemy import String,create_engine
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.advanced import Search
from pyweb.database import Model

class Search1289(Model):
    __tablename__="search_1289"
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]=mapped_column(String)

def test_search_validates_fields_and_escapes_term():
    with pytest.raises(ValueError):Search(Search1289,"title")
    with pytest.raises(TypeError):Search(Search1289,["id"])
    engine=create_engine("sqlite://")
    Search1289.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([Search1289(title="100%"),Search1289(title="100x")])
        session.flush()
        search=Search(Search1289,["title"])
        assert [row.title for row in search.query(session,"%").get()]==["100%"]
        with pytest.raises(ValueError):search.query(session,"x"*4097)
    engine.dispose()
