import pytest
from sqlalchemy import create_engine,select,column,literal
from pyweb import orm_query_filter_operators as f
C={"n":column("n"),"name":column("name")}
R=[("n","gte",2)]
def test_policy(): assert f.filter_policy(C,{"n":["eq","eq"]})=={"n":("eq",)}
def test_intersection(): assert f.filter_policy_intersection(C,{"n":["eq","gt"]},{"n":["gt"]})=={"n":("gt",)}
def test_fields(): assert f.filter_fields(C,R)==("n",)
def test_documents(): assert f.filter_documents(C,R)==({"field":"n","operator":"gte","value":2},)
def test_exclude(): assert f.filter_exclude_fields(C,R,["n"])==()
def test_between(): assert "AND" in str(f.filter_between(select(C["n"]),C,"n",1,3))
def test_not_between(): assert " OR " in str(f.filter_not_between(select(C["n"]),C,"n",1,3))
def test_contains():
    query=f.filter_literal_contains(select(literal("a%b")),{"name":literal("a%b")},"name","%")
    with create_engine("sqlite://").connect() as conn: assert conn.execute(query).scalar()=="a%b"
def test_require():
    with pytest.raises(ValueError): f.filter_require_fields(C,R,["name"])
def test_compile(): assert "n >=" in str(f.filter_compile(C,R,{"n":["gte"]})(select(C["n"])))
