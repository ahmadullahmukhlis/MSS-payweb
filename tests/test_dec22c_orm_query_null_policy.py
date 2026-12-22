import pytest
from sqlalchemy import column,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from types import SimpleNamespace
from pyweb.orm_query_null_policy import *
C={"a":column("a"),"b":column("b")};S=select(C["a"])
def test_fields():assert len(null_field_selection(C,["a"]))==1
def test_any():assert " OR " in str(null_any(S,C,["a","b"]))
def test_all():assert " AND " in str(null_all(S,C,["a","b"]))
def test_nany():assert "IS NOT NULL" in str(nonnull_any(S,C,["a"]))
def test_nall():assert "IS NOT NULL" in str(nonnull_all(S,C,["a"]))
def test_eq():assert "DISTINCT FROM" in str(null_safe_equals(C["a"],1))
def test_ne():assert "DISTINCT FROM" in str(null_safe_not_equals(C["a"],1))
def test_sort():assert "NULLS FIRST" in str(null_sort(C["a"],nulls_first=True))
def test_coalesce():assert "coalesce" in str(null_coalesce_column(C["a"],0))
def test_model():
    class B(DeclarativeBase):pass
    class R(B):
        __tablename__="null_row"
        id:Mapped[int]=mapped_column(primary_key=True)
    assert "IS NULL" in str(null_model_filters(SimpleNamespace(model=R,_select=lambda:select(R)),[("id",True)]))
