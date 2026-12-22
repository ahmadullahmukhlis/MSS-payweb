import pytest
from sqlalchemy import column,select,String
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from types import SimpleNamespace as N
from pyweb.orm_query_literal_search import *
class Base(DeclarativeBase):pass
class Row(Base):
    __tablename__="search_rows"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String)
Q=N(model=Row,_select=lambda:select(Row))
R=[{"fields":["name"],"term":"a","mode":"prefix","case_sensitive":False}]
def test_model():assert tuple(search_model_columns(Row,["name"]))==("name",)
def test_filter():assert "WHERE" in str(search_model_filter(Q,["name"],"a"))
def test_policy():assert search_clause_policy(R)==tuple(R)
def test_expression():assert "LIKE" in str(search_clause_expression({"name":Row.name},R)).upper()
def test_query():assert "WHERE" in str(search_clause_query(select(Row),{"name":Row.name},R))
def test_fields():assert search_clause_fields(R)==("name",)
def test_clauses():assert "WHERE" in str(search_model_clauses(Q,R))
def test_authorized():
    with pytest.raises(PermissionError):search_clause_authorized(Q,R,actor=None,authorize=lambda *_:True)
def test_report():assert search_clause_report(R)["clauses"]==1
def test_budget():assert search_clause_require_budget(R,1)==tuple(R)
