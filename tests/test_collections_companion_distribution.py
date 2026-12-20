import importlib
from pathlib import Path
from itertools import count
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/collections/src"))
    return importlib.import_module("mss_pyweb_collections")
def test_batches(pkg):assert [c.all() for c in pkg.bounded_batches(range(5),size=2)]==[[0,1],[2,3],[4]]
def test_empty(pkg):assert list(pkg.bounded_batches([]))==[]
def test_exact(pkg):assert [c.all() for c in pkg.bounded_batches([1],maximum=1)]==[[1]]
def test_infinite(pkg):
    with pytest.raises(ValueError):list(pkg.bounded_batches(count(),size=2,maximum=5))
def test_lazy(pkg):
    calls=[]
    def items():
        for i in range(5):calls.append(i);yield i
    g=pkg.bounded_batches(items(),size=2)
    assert not calls and next(g).all()==[0,1] and calls==[0,1]
@pytest.mark.parametrize("opts",[{"size":0},{"maximum":True},{"maximum":-1}])
def test_invalid(pkg,opts):
    with pytest.raises(ValueError):list(pkg.bounded_batches([],**opts))
def test_scalar(pkg):
    with pytest.raises(ValueError):list(pkg.bounded_batches("abc"))
def test_map(pkg):assert next(pkg.bounded_batches([1,2])).map(lambda n:n*2).all()==[2,4]
