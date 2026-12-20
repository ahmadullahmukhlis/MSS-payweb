import importlib
from pathlib import Path
import pytest
from pydantic import BaseModel
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/pagination/src"))
    return importlib.import_module("mss_pyweb_pagination")
@pytest.fixture
def resource(pkg):
    class Schema(BaseModel):id:int
    class Public(pkg.Resource):schema=Schema
    return Public
def test_projection(pkg,resource):assert pkg.Page([{"id":1,"secret":"x"}],total=1).response(resource,url="/items")["data"]==[{"id":1}]
def test_links(pkg,resource):
    p=pkg.Page([{"id":2}],total=3,page=2,per_page=1).response(resource,url="/items?sort=name")
    assert p["links"]["next"]=="/items?sort=name&page=3"
def test_empty(pkg,resource):assert pkg.Page([],total=0).response(resource,url="/items")["meta"]["from"] is None
def test_final(pkg,resource):assert pkg.Page([{"id":3}],total=3,page=3,per_page=1).response(resource,url="/items")["links"]["next"] is None
def test_generator(pkg,resource):assert pkg.Page(iter([{"id":1}]),total=1).response(resource,url="/items")["data"]==[{"id":1}]
@pytest.mark.parametrize("options",[{"total":1,"page":2},{"total":1,"per_page":101},{"total":True},{"total":0}])
def test_invalid(pkg,options):
    with pytest.raises(ValueError):pkg.Page([{"id":1}],**options)
def test_external(pkg,resource):
    with pytest.raises(ValueError):pkg.Page([],total=0).response(resource,url="//example.org/items")
