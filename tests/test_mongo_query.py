import pytest
from pyweb.mongo_store import Documents
from pyweb.mongo_query import Query

def test_immutable_validation():
    store=Documents(None,"a",fields=["price"])
    query=Query(store)
    selected=query.where("price","gte",10)
    assert query.filters==()
    assert selected.predicate()=={"$and":[{"tenant":"a"},{"price":{"$gte":10}}]}
    for field,op,value in [("tenant","eq","b"),("price","eq",{"$ne":None}),("price","$where","code")]:
        with pytest.raises(ValueError):query.where(field,op,value)

def test_scoped_page():
    mock=pytest.importorskip("mongomock")
    collection=mock.MongoClient().demo.records
    a=Documents(collection,"a",fields=["price"])
    b=Documents(collection,"b",fields=["price"])
    for store,identity,price in [(a,"one",10),(a,"two",20),(b,"one",30)]:
        store.create({"price":price},identity=identity)
    q=Query(a).where("price","in",[10,20])
    first=q.page(limit=1)
    assert first["data"][0]["id"]=="one" and first["next_after"]=="one"
    assert q.page(after="one")["data"][0]["id"]=="two"
    assert not Query(a).where("price","gt",25).exists()
