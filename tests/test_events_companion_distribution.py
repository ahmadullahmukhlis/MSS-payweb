import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/events/src"))
    return importlib.import_module("mss_pyweb_events")
def test_dispatch(pkg):
    events=pkg.Events();calls=[]
    with pkg.subscription(events,"created",calls.append):events.dispatch("created",1)
    assert calls==[1]
def test_cleanup(pkg):
    events=pkg.Events()
    with pkg.subscription(events,"a",lambda _:None):assert events.listener_count("a")==1
    assert events.listener_count("a")==0
def test_exception(pkg):
    events=pkg.Events()
    with pytest.raises(RuntimeError):
        with pkg.subscription(events,"a",lambda _:None):raise RuntimeError("x")
    assert not events.has_listeners("a")
def test_existing(pkg):
    events=pkg.Events();fn=lambda _:None;events.listen("a",fn)
    with pkg.subscription(events,"a",fn):assert events.listener_count("a")==2
    assert events.listener_count("a")==1
def test_nested(pkg):
    events=pkg.Events();fn=lambda _:None
    with pkg.subscription(events,"a",fn):
        with pkg.subscription(events,"a",fn):assert events.listener_count("a")==2
        assert events.listener_count("a")==1
def test_result(pkg):
    events=pkg.Events()
    with pkg.subscription(events,"a",lambda v:v+1):assert events.dispatch("a",1)==[2]
def test_event(pkg):
    with pytest.raises(ValueError):
        with pkg.subscription(pkg.Events(),"",lambda _:None):pass
def test_listener(pkg):
    with pytest.raises(TypeError):
        with pkg.subscription(pkg.Events(),"a",None):pass
def test_async(pkg):
    async def fn(v):return v
    with pytest.raises(TypeError):
        with pkg.subscription(pkg.Events(),"a",fn):pass
def test_other_event(pkg):
    events=pkg.Events();events.listen("b",lambda _:None)
    with pkg.subscription(events,"a",lambda _:None):pass
    assert events.has_listeners("b")
