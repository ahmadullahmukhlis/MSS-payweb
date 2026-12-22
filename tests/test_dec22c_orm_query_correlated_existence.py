import pytest
from sqlalchemy import column,select,create_engine,literal
from sqlalchemy.orm import Session
from types import SimpleNamespace as N
from pyweb.orm_query_correlated_existence import *
C=column("id");S=select(C);Q=N(_select=lambda:select(literal(1)))
def test_clause():assert "EXISTS" in str(existence_clause(Q))
def test_filter():assert "WHERE" in str(existence_filter(S,Q))
def test_any():assert " OR " in str(existence_any(S,[Q,Q]))
def test_all():assert " AND " in str(existence_all(S,[Q,Q]))
def test_none():assert "NOT" in str(existence_none(S,[Q]))
def test_registry():assert existence_registry({"a":Q})=={"a":Q}
def test_named():assert "NOT" in str(existence_named(S,{"a":Q},{"a":False}))
def test_auth():
    with pytest.raises(PermissionError):existence_authorized(S,{"a":Q},{"a":True},actor=None,authorize=lambda *_:True)
def test_projection():assert "AS a" in str(existence_projection(S,{"a":Q}))
def test_scalar():
    with Session(create_engine("sqlite://")) as s:assert existence_scalar(s,Q)
