from itertools import repeat
from sqlalchemy import table,column,select
from pyweb import orm_query_literal_search as search
import pytest

def test_bounded_columns():
    t=table("items",column("name"))
    for fn in (search.literal_search,search.search_all_terms,search.search_any_terms):
        with pytest.raises(ValueError):fn(select(t),repeat(t.c.name),"test")

def test_authorized_snapshot(monkeypatch):
    rows=[{"fields":["name"],"term":"a","mode":"contains","case_sensitive":False}]
    def authorize(actor,field):
        rows[0]["fields"].append("secret")
        return True
    monkeypatch.setattr(search,"search_model_clauses",lambda query,clauses,**options:clauses)
    assert search.search_clause_authorized(None,rows,actor="owner",authorize=authorize)[0]["fields"]==["name"]
