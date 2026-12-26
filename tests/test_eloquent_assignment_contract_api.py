import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_assignment_contract_api_i"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    with Eloquent.transaction(db) as session:
        contract = Item.assignment_contract({"name": lambda v: isinstance(v, str)}, required=("name",))
        allow = lambda *args: True
        item = Item.create_authorized({"name": "first"}, contract, actor="test", authorize=allow)
        assert item.id is not None
        item.update_authorized({"name": "second"}, contract, actor="test", authorize=allow)
        assert item.name == "second"
        with pytest.raises(PermissionError):
            Item.create_authorized({"name": "denied"}, contract, actor="test", authorize=lambda *args: False)
        assert Item.count() == 1
    db.dispose()
