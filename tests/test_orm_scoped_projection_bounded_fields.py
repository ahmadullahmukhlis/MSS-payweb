import pytest
from itertools import repeat
from types import SimpleNamespace
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb import orm_scoped_existence_contract as scope

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="scoped_projection_safe"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    secret:Mapped[str]

def test_projection_validation(monkeypatch):
    query=SimpleNamespace(model=Item)
    monkeypatch.setattr(scope,"scope_require_many",lambda *args,**kwargs:[SimpleNamespace(to_dict=lambda include:{k:"x" for k in include})])
    assert scope.scope_project_many(query,[1],["name"])==[{"name":"x"}]
    for fields in (["secret"],["unknown"],["name","name"],repeat("name")):
        with pytest.raises(ValueError):scope.scope_project_many(query,[1],fields)
