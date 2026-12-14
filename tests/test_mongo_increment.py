import pytest
from pyweb.mongo_store import Documents
from pyweb.mongo_increment import increment

def test_version_scope_and_field_restrictions():
    mock=pytest.importorskip("mongomock")
    c=mock.MongoClient().db.records
    a=Documents(c,"a",fields=["count","name"])
    b=Documents(c,"b",fields=["count","name"])
    a.create({"count":3,"name":"one"},identity="id")
    b.create({"count":9,"name":"two"},identity="id")
    assert increment(a,"id",0,{"count":2},allowed={"count"})
    assert a.get("id")["count"]==5 and a.get("id")["version"]==1
    assert not increment(a,"id",0,{"count":1},allowed={"count"})
    assert b.get("id")["count"]==9
    assert not increment(a,"id",1,{"name":1},allowed={"name"})
    with pytest.raises(ValueError):increment(a,"id",1,{"version":1},allowed={"count"})
    with pytest.raises(ValueError):increment(a,"id",1,{"count":True},allowed={"count"})
