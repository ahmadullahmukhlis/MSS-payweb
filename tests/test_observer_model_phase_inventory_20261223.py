import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.observer_registry import ObserverRegistry
class Example(Model):
    __tablename__="observer_inventory_example_20261223"
    id:Mapped[int]=mapped_column(primary_key=True)
class Handler:
    def before_insert(self,*args): pass
@pytest.fixture
def o():
    registry=ObserverRegistry().register("one",Example,Handler())
    yield registry
    registry.clear()

def test_require_names(o):
    assert o.require_names("one")==("one",)

def test_models(o):
    assert o.models()==(Example,)

def test_model_counts(o):
    assert o.model_counts()=={Example:1}

def test_phase_catalog(o):
    assert o.phase_catalog()["before_insert"]==("one",)

def test_model_catalog(o):
    assert o.model_catalog(Example)=={"one":{"callbacks":("before_insert",)}}

def test_has_model(o):
    assert o.has_model(Example)

def test_remove_for_phase(o):
    assert o.remove_for_phase("before_insert",model=Example)==1

def test_register_many(o):
    assert o.register_many([("two",Example,Handler())]).count()==2

def test_rename(o):
    assert o.rename("one","two").names()==("two",)

def test_names_under(o):
    assert o.names_under("o")==("one",)
