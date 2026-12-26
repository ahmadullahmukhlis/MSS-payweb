from types import SimpleNamespace
from sqlalchemy import select,literal
import pytest
from pyweb.orm_query_correlated_existence import existence_authorized

def test_selection_isolated(monkeypatch):
    from pyweb import orm_query_correlated_existence as module
    queries={"a":SimpleNamespace(_select=lambda:select(literal(1))),"b":SimpleNamespace(_select=lambda:select(literal(2)))}
    selection={"a":True}
    def authorize(actor,key):
        selection["b"]=True
        return True
    monkeypatch.setattr(module,"existence_named",lambda stmt,rows,selected:selected)
    assert existence_authorized(None,queries,selection,actor="owner",authorize=authorize)=={"a":True}
    with pytest.raises(ValueError):existence_authorized(None,queries,{"unknown":True},actor="owner",authorize=lambda *args:pytest.fail("Invalid selection"))
