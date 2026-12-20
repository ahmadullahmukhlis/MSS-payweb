import pytest
from sqlalchemy import create_engine
from types import SimpleNamespace
from pyweb.database_view_inventory_contract import require_views
@pytest.fixture
def db():
    engine=create_engine("sqlite://")
    with engine.begin() as c:
        c.exec_driver_sql("CREATE VIEW a AS SELECT 1")
        c.exec_driver_sql("CREATE VIEW b AS SELECT 2")
    yield SimpleNamespace(engine=engine)
    engine.dispose()
def test_subset(db): assert require_views(db,["a"])==["a"]
def test_exact(db): assert require_views(db,iter(["b","a"]),exact=True)==["a","b"]
def test_unexpected(db):
    with pytest.raises(ValueError): require_views(db,["a"],exact=True)
def test_missing(db):
    with pytest.raises(ValueError): require_views(db,["missing"])
@pytest.mark.parametrize("names,options",[
    ("a",{}),(None,{}),([" "],{}),(["a","b"],{"maximum":1}),
    (["a"],{"exact":1}),(["a"],{"schema":"\n"})
])
def test_preflight(names,options):
    with pytest.raises(ValueError): require_views(None,names,**options)
