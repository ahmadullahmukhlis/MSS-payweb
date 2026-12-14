import pytest
from pyweb.mongo_store import Documents

def test_tenant_boundaries_and_versions():
    mongomock=pytest.importorskip("mongomock")
    collection=mongomock.MongoClient().demo.records
    a=Documents(collection,"a",fields=["title"])
    b=Documents(collection,"b",fields=["title"])
    a.ensure_indexes()
    a.create({"title":"A"},identity="one")
    b.create({"title":"B"},identity="one")
    assert a.get("one")["title"]=="A"
    assert b.get("one")["title"]=="B"
    assert a.update("one",0,{"title":"AA"})
    assert not a.update("one",0,{"title":"lost"})
    assert not b.remove("one",1)
    assert a.page()["data"]==[{"id":"one","version":1,"title":"AA"}]
    assert a.remove("one",1) and b.get("one") is not None

def test_reject_operator_injection_without_driver():
    store=Documents(None,"tenant",fields=["title"])
    with pytest.raises(ValueError): store.create({"$set":{"title":"x"}})
    with pytest.raises(ValueError): store.get({"$ne":None})
