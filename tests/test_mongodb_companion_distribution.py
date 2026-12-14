import importlib
import importlib.util
import tomllib
from pathlib import Path
import pytest

def test_companion_metadata_and_public_api():
    root=Path(__file__).resolve().parents[1]
    pkg=root/"packages/mongodb"
    meta=tomllib.loads((pkg/"pyproject.toml").read_text())["project"]
    core=tomllib.loads((root/"pyproject.toml").read_text())["project"]
    assert meta["version"]==core["version"]
    assert "mss-pyweb=="+core["version"] in meta["dependencies"]
    assert "pymongo>=4.9,<5" in meta["dependencies"]
    spec=importlib.util.spec_from_file_location("mss_pyweb_mongodb",pkg/"src/mss_pyweb_mongodb/__init__.py")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    expected={"Documents":"mongo_store","Query":"mongo_query","count":"mongo_aggregates",
        "aggregate":"mongo_aggregates","distinct":"mongo_aggregates","NestedDocuments":"mongo_nested",
        "nested_page":"mongo_nested_pages","increment":"mongo_increment","query_nested":"mongo_nested_query"}
    assert set(mod.__all__)==set(expected)
    for name,module in expected.items():
        assert getattr(mod,name) is getattr(importlib.import_module("pyweb."+module),name)
    mock=pytest.importorskip("mongomock")
    collection=mock.MongoClient().db.records
    a=mod.Documents(collection,"a",fields=["amount"])
    b=mod.Documents(collection,"b",fields=["amount"])
    a.create({"amount":1},identity="one")
    b.create({"amount":99},identity="one")
    assert mod.increment(a,"one",0,{"amount":2},allowed={"amount"})
    assert mod.Query(a).first()["amount"]==3
    assert mod.Query(b).first()["amount"]==99
