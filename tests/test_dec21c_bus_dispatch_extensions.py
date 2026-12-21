import importlib
from pathlib import Path
import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
@pytest.fixture
def bus(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/'packages/bus/src'))
    cls=importlib.import_module('mss_pyweb_bus').Bus
    return cls().register('double',lambda x:x*2)
def test_has(bus): assert bus.has('double')
def test_register_if_missing(bus): assert not bus.register_if_missing('double',lambda x:0)
def test_forget(bus): assert bus.forget('double')
def test_count(bus): assert bus.count()==1
def test_missing(bus): assert bus.missing(['double','other'])==('other',)
def test_dispatch_sync_if(bus): assert bus.dispatch_sync_if(True,'double',3)==6
def test_dispatch_sync_many(bus): assert bus.dispatch_sync_many([('double',2),('double',3)])==(4,6)
def test_dispatch_if(bus): assert bus.dispatch_if(False,'double',2) is None
def test_dispatch_unless(bus): assert bus.dispatch_unless(True,'double',2) is None
def test_dispatch_many(bus):
    db=Database('sqlite://')
    Job.__table__.create(db.engine)
    queue=Queue(db);queue.register('double',lambda x:x*2)
    bus.queue=queue
    ids=bus.dispatch_many([('double',2,0),('double',3,0)])
    assert len(ids)==2
    with db.transaction() as s: assert Job.query(s).count()==2
    db.engine.dispose()
