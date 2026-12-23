import pytest
from sqlalchemy import Integer
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model
from pyweb.observer_registry import ObserverRegistry

class ObserverExample(Model):
    __tablename__ = "dec23_observer_example"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)

class OtherExample(Model):
    __tablename__ = "dec23_observer_other"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)

class Observer:
    def before_insert(self, *args):
        pass

def test_observer_inventory():
    registry = ObserverRegistry()
    try:
        registry.register("a",ObserverExample,Observer())
        assert registry.phases_for("a") == ("before_insert",)
        assert registry.model_for("a") is ObserverExample
        assert registry.names_for_phase("before_insert") == ("a",)
        assert registry.count_for(ObserverExample) == 1
        assert registry.has_phase("a","before_insert")
        assert registry.missing("a","b") == ("b",)
        with registry.using_many([("b",OtherExample,Observer()),("c",ObserverExample,Observer())]):
            assert registry.phase_counts()["before_insert"] == 3
            assert registry.phase_counts(model=OtherExample)["before_insert"] == 1
        assert registry.names() == ("a",)
        with pytest.raises(ValueError):
            with registry.using_many([("b",OtherExample,Observer()),("a",OtherExample,Observer())]):
                pass
        assert registry.names() == ("a",)
        assert registry.remove_many("missing") == 0
        assert registry.remove_for(ObserverExample) == 1
    finally:
        registry.clear()
