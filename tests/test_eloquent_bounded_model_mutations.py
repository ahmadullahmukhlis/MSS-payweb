import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_bounded_model_mutations_j"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    with Eloquent.transaction(db) as session:
        first = Item.create(name="first")
        second = Item.create(name="second")
        with pytest.raises(ValueError):
            Item.update_matching(values={"name": "bad"})
        with pytest.raises(ValueError):
            Item.delete_matching()
        Item.update_matching(Item.id == first.id, values={"name": "changed"})
        session.expire_all()
        assert Item.find(first.id).name == "changed"
        assert Item.find(second.id).name == "second"
        Item.delete_matching(Item.id == first.id)
        assert Item.count() == 1
    db.dispose()
