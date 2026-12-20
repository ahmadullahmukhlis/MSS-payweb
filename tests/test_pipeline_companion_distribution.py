import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/pipeline/src"))
    return importlib.import_module("mss_pyweb_pipeline")
def test_empty(pkg):assert pkg.Pipeline().run(2,lambda x:x+1)==3
def test_order(pkg):
    p=pkg.Pipeline([lambda x,n:n(x+1),lambda x,n:n(x*2)])
    assert p.run(2,lambda x:x)==6
def test_short_circuit(pkg):assert pkg.Pipeline([lambda x,n:"stop"]).run(1,lambda x:1/0)=="stop"
def test_immutable(pkg):
    p=pkg.Pipeline();q=p.through(lambda x,n:n(x+1))
    assert p.run(1,lambda x:x)==1 and q.run(1,lambda x:x)==2
def test_double(pkg):
    def twice(x,n):n(x);return n(x)
    with pytest.raises(RuntimeError):pkg.Pipeline([twice]).run(1,lambda x:x)
def test_expired(pkg):
    calls=[]
    pkg.Pipeline([lambda x,n:calls.append(n)]).run(1,lambda x:x)
    with pytest.raises(RuntimeError):calls[0](1)
def test_limit(pkg):
    with pytest.raises(ValueError):pkg.Pipeline([lambda x,n:n(x)]*33)
def test_bad_step(pkg):
    with pytest.raises(TypeError):pkg.Pipeline([None])
def test_async(pkg):
    async def fn(x):return x
    with pytest.raises(TypeError):pkg.Pipeline().run(1,fn)
def test_exception(pkg):
    def fail(x):raise LookupError("test")
    with pytest.raises(LookupError):pkg.Pipeline().run(1,fail)
