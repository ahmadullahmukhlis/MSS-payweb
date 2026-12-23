
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.advanced import Search

class SearchCompositionRow(Model):
    __tablename__="search_composition_row_20261223"
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]
    body:Mapped[str]

def test_search_composition():
    db=Database("sqlite://")
    SearchCompositionRow.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            SearchCompositionRow.create(s,id=1,title="Alpha",body="Alpha")
            SearchCompositionRow.create(s,id=2,title="Alpha Beta",body="Beta")
            SearchCompositionRow.create(s,id=3,title="Other",body="Other")
            search=Search(SearchCompositionRow,["title","body"])
            assert search.exact_all(s,"alpha").count()==1
            assert search.prefix_all(s,"alpha").count()==1
            assert search.suffix_all(s,"beta").count()==1
            assert search.exclude_fields("body").fields==("title",)
            assert search.query_tokens(s,"alpha beta").count()==1
            assert search.query_tokens(s,"alpha beta",require_all=False).count()==2
            query=SearchCompositionRow.query(s).where("id",2)
            assert search.query_within(query,"alpha").count()==1
            assert search.first_match(s,"alpha",order_by="id").id==1
            assert set(search.match_values(s,"alpha","id"))=={1,2}
            assert search.count_fields(s,"alpha")=={"title":2,"body":1}
            assert search.matching_fields(s,"beta")==("title","body")
            with pytest.raises(ValueError):
                search.exclude_fields("title","body")
    finally:
        db.dispose()
