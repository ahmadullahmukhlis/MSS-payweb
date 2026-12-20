import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/bus/src"))
    return importlib.import_module("mss_pyweb_bus")
def test_sync(pkg):assert pkg.Bus().register("double",lambda x:x*2).dispatch_sync("double",3)==6
def test_payload(pkg):assert pkg.Bus().register("x",lambda x:x).dispatch_sync("x") is None
def test_unknown(pkg):
    with pytest.raises(ValueError):pkg.Bus().dispatch_sync("x")
def test_duplicate(pkg):
    b=pkg.Bus().register("x",lambda x:x)
    with pytest.raises(ValueError):b.register("x",lambda x:x)
def test_name(pkg):
    with pytest.raises(ValueError):pkg.Bus().register("",lambda x:x)
def test_async(pkg):
    async def fn(x):return x
    with pytest.raises(TypeError):pkg.Bus().register("x",fn)
def test_inventory(pkg):
    b=pkg.Bus().register("z",lambda x:x).register("a",lambda x:x)
    assert b.names()==("a","z")
def test_no_queue(pkg):
    with pytest.raises(RuntimeError):pkg.Bus().dispatch("x")
def test_queue(pkg):
    from pyweb.database import Database
    from pyweb.queue import Job
    db=Database("sqlite://")
    try:
        Job.__table__.create(db.engine)
        q=pkg.Queue(db);q.register("x",lambda x:x)
        b=pkg.Bus(q).register("x",lambda x:x)
        assert isinstance(b.dispatch("x",{"a":1}),int)
    finally:db.engine.dispose()
def test_exports(pkg):assert all(hasattr(pkg,n) for n in pkg.__all__)
