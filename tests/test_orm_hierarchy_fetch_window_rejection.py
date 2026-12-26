import pytest
from sqlalchemy import ForeignKey,select
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Query
from pyweb.orm_hierarchy_traversal import Hierarchy

class Node(Model):
    __tablename__="hierarchy_fetch_guard"
    id:Mapped[int]=mapped_column(primary_key=True)
    parent:Mapped[int|None]=mapped_column(ForeignKey("hierarchy_fetch_guard.id"))

def test_fetch_scope_rejected(monkeypatch):
    query=object.__new__(Query)
    query.model=Node
    monkeypatch.setattr(Query,"_select",lambda self:select(Node).fetch(2))
    with pytest.raises(ValueError,match="unpaginated"):Hierarchy(query,"parent",actor="owner",authorize=lambda *args:True)
