import importlib
from pathlib import Path
from itertools import count
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/support/src"))
    return importlib.import_module("mss_pyweb_support")
def test_list(pkg):assert pkg.collect_bounded([1,2]).all()==[1,2]
def test_generator(pkg):assert pkg.collect_bounded(iter([1,2])).all()==[1,2]
def test_exact(pkg):assert pkg.collect_bounded([1],maximum=1).all()==[1]
def test_empty(pkg):assert pkg.collect_bounded([],maximum=0).all()==[]
def test_infinite(pkg):
    with pytest.raises(ValueError):pkg.collect_bounded(count(),maximum=5)
def test_boolean(pkg):
    with pytest.raises(ValueError):pkg.collect_bounded([],maximum=True)
def test_scalar(pkg):
    with pytest.raises(ValueError):pkg.collect_bounded("abc")
def test_map(pkg):assert pkg.collect_bounded([1,2]).map(lambda n:n*2).all()==[2,4]
def test_str(pkg):assert pkg.Str.snake("Product Name")=="product_name"
def test_exports(pkg):assert all(hasattr(pkg,n) for n in pkg.__all__)
