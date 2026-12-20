import importlib
from pathlib import Path
import pytest
pytest.importorskip('redis')
from redis.exceptions import ConnectionError,TimeoutError
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/redis/src"))
    return importlib.import_module("mss_pyweb_redis")
class Client:
    def __init__(self,value):self.value=value;self.calls=0
    def ping(self):
        self.calls+=1
        if isinstance(self.value,Exception):raise self.value
        return self.value
def test_ready(pkg):assert pkg.redis_health(Client(True))["ready"]
def test_false(pkg):assert not pkg.redis_health(Client(False))["ready"]
def test_elapsed(pkg):
    clock=iter([0,0.125]);assert pkg.redis_health(Client(True),clock=lambda:next(clock))["elapsed_ms"]==125
@pytest.mark.parametrize("exc",[ConnectionError("private"),TimeoutError("private")])
def test_error(pkg,exc):assert pkg.redis_health(Client(exc))=={"ready":False,"elapsed_ms":None}
def test_once(pkg):
    c=Client(True);pkg.redis_health(c);assert c.calls==1
def test_type(pkg):
    with pytest.raises(TypeError):pkg.redis_health(None)
def test_clock(pkg):
    clock=iter([1,0])
    with pytest.raises(ValueError):pkg.redis_health(Client(True),clock=lambda:next(clock))
def test_programming_error(pkg):
    with pytest.raises(RuntimeError):pkg.redis_health(Client(RuntimeError("bug")))
def test_exports(pkg):assert all(hasattr(pkg,n) for n in pkg.__all__)
