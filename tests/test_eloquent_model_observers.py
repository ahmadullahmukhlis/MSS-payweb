import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel
from pyweb.observer_registry import ObserverRegistry


class ObservedExample(EloquentModel):
    __tablename__ = "eloquent_observed_examples"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


class OtherObservedExample(EloquentModel):
    __tablename__ = "eloquent_other_observed_examples"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_model_observer_lifecycle():
    db = Database("sqlite:///:memory:")
    registry = ObserverRegistry()
    calls = []

    class Observer:
        def before_insert(self, target, connection):
            calls.append(("creating", target.name))

        def after_insert(self, target, connection):
            calls.append(("created", target.name))

        def before_update(self, target, connection):
            calls.append(("updating", target.name))

        def after_delete(self, target, connection):
            calls.append(("deleted", target.name))

    try:
        Model.metadata.create_all(db.engine, tables=[ObservedExample.__table__])
        observer = Observer()
        assert ObservedExample.observe(observer, registry=registry, name="example") is observer
        assert ObservedExample.observer_names(registry=registry) == ("example",)
        assert not OtherObservedExample.forget_observer("example", registry=registry)
        with Eloquent.transaction(db):
            item = ObservedExample.create(name="first")
            item.name = "second"
            item.save()
            item.delete(force=True)
        assert calls == [("creating", "first"), ("created", "first"),
                         ("updating", "second"), ("deleted", "second")]
        assert ObservedExample.forget_observer("example", registry=registry)
        with Eloquent.transaction(db):
            ObservedExample.create(name="quiet")
        assert len(calls) == 4
        assert not ObservedExample.forget_observer("example", registry=registry)
        with pytest.raises(TypeError):
            ObservedExample.observe(observer, registry=None, name="invalid")
    finally:
        registry.clear()
        db.dispose()
