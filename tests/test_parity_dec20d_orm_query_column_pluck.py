from sqlalchemy import create_engine,select,literal,union_all
from sqlalchemy.orm import Session
from pyweb.orm_query_column_pluck import pluck
import pytest

def test_duplicate_keys():
    source=union_all(select(literal(1).label("k"),literal("a").label("v")),select(literal(1),literal("b"))).subquery()
    stmt=select(source).order_by(source.c.v)
    with Session(create_engine("sqlite://")) as session:
        assert pluck(session,stmt,source.c.v,key_column=source.c.k,duplicates="first")=={1:"a"}
        assert pluck(session,stmt,source.c.v,key_column=source.c.k,duplicates="last")=={1:"b"}
        with pytest.raises(ValueError):pluck(session,stmt,source.c.v,key_column=source.c.k)
