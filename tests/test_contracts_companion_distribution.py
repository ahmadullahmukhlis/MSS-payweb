import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/contracts/src"))
    return importlib.import_module("mss_pyweb_contracts")
def test_cache(pkg):
    from pyweb.services import Cache
    assert pkg.check_contract("cache",Cache())["ready"]
def test_events(pkg):
    from pyweb.services import Events
    assert pkg.check_contract("events",Events())["ready"]
def test_storage(pkg,tmp_path):
    from pyweb.filesystem import Storage
    assert pkg.check_contract("storage",Storage(tmp_path))["ready"]
def test_queue(pkg):
    from pyweb.queue import Queue
    assert pkg.check_contract("queue",Queue(None))["ready"]
def test_missing(pkg):assert pkg.check_contract("cache",object())["missing"]==("get","put","forget")
def test_noncallable(pkg):
    class Bad:dispatch=1
    assert not pkg.check_contract("queue",Bad())["ready"]
def test_protocol(pkg):
    from pyweb.services import Cache
    assert isinstance(Cache(),pkg.CacheContract)
def test_unknown(pkg):
    with pytest.raises(ValueError):pkg.check_contract("unknown",object())
def test_no_invoke(pkg):
    class Adapter:
        def dispatch(self,*args):raise AssertionError("not called")
    assert pkg.check_contract("queue",Adapter())["ready"]
def test_exports(pkg):assert all(hasattr(pkg,n) for n in pkg.__all__)
