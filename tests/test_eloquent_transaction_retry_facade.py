import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel

class Item(EloquentModel):
    __tablename__ = "eloquent_transaction_retry_facade_i"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

def test_integration():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Item.__table__])
    with Eloquent.transaction(db) as session:
        assert Item.retry_transaction_policy(attempts=1)["attempts"] == 1
        assert Item.retry_transaction_budget(Item.retry_transaction_policy(attempts=1)) == 0
    result = Item.retry_transaction(db, lambda model, s: model.create(s, name="retry").id, attempts=1)
    with Eloquent.transaction(db):
        assert Item.find(result).name == "retry"
    db.dispose()
