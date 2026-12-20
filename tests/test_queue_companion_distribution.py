import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/queue/src"))
    return importlib.import_module("mss_pyweb_queue")
@pytest.fixture
def queue(pkg):
    from pyweb.database import Database
    db=Database("sqlite://")
    pkg.Job.__table__.create(db.engine)
    q=pkg.Queue(db);q.register("sample",lambda data:None)
    yield q
    db.engine.dispose()
def test_batch(pkg,queue):
    assert len(pkg.enqueue_batch(queue,[("sample",{"id":1},0),("sample",{"id":2},1)]))==2
def test_empty(pkg,queue):assert pkg.enqueue_batch(queue,[])==[]
def test_iter(pkg,queue):assert len(pkg.enqueue_batch(queue,iter([("sample",None,0)])))==1
def test_limit(pkg,queue):
    with pytest.raises(ValueError):pkg.enqueue_batch(queue,[("sample",None,0)]*2,maximum=1)
def test_budget(pkg,queue):
    with pytest.raises(ValueError):pkg.enqueue_batch(queue,[("sample","too long",0)],maximum_bytes=2)
def test_unknown(pkg,queue):
    with pytest.raises(ValueError):pkg.enqueue_batch(queue,[("bad",None,0)])
def test_delay(pkg,queue):
    with pytest.raises(ValueError):pkg.enqueue_batch(queue,[("sample",None,True)])
def test_scalar(pkg,queue):
    with pytest.raises(ValueError):pkg.enqueue_batch(queue,"bad")
def test_nonfinite(pkg,queue):
    with pytest.raises(ValueError):pkg.enqueue_batch(queue,[("sample",float("nan"),0)])
def test_atomic_preflight(pkg,queue):
    with pytest.raises(ValueError):pkg.enqueue_batch(queue,[("sample",None,0),("bad",None,0)])
    with queue.db.transaction() as s:assert pkg.Job.query(s).count()==0
