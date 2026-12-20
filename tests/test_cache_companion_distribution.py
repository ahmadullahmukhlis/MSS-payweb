import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/cache/src"))
    return importlib.import_module("mss_pyweb_cache")
@pytest.fixture
def cache(pkg):return pkg.Cache()
def test_isolation(pkg,cache):
    a=pkg.Namespace(cache,"a");b=pkg.Namespace(cache,"b");a.put("id",1);b.put("id",2)
    assert a.get("id")==1 and b.get("id")==2
def test_storage(pkg,cache):
    pkg.Namespace(cache,"a").put("key",3);assert cache.get("a:key")==3
def test_missing(pkg,cache):assert pkg.Namespace(cache,"a").get("key",42)==42
def test_none(pkg,cache):
    n=pkg.Namespace(cache,"a");n.put("key",None);assert n.has("key")
def test_forget(pkg,cache):
    a=pkg.Namespace(cache,"a");b=pkg.Namespace(cache,"b");a.put("k",1);b.put("k",2);a.forget("k")
    assert not a.has("k") and b.has("k")
@pytest.mark.parametrize("key",["","a:b","../x"])
def test_key(pkg,cache,key):
    with pytest.raises(ValueError):pkg.Namespace(cache,"a").get(key)
def test_prefix(pkg,cache):
    with pytest.raises(ValueError):pkg.Namespace(cache,"a:b")
def test_adapter(pkg):
    with pytest.raises(TypeError):pkg.Namespace(None,"a")
