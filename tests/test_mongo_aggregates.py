import pytest
from pyweb.mongo_store import Documents
from pyweb.mongo_query import Query
from pyweb.mongo_aggregates import count,aggregate,distinct
def test_tenant_aggregate():
    mock=pytest.importorskip("mongomock")
    c=mock.MongoClient().db.records
    a=Documents(c,"a",fields=["amount","kind"]);b=Documents(c,"b",fields=["amount","kind"])
    for store,n,k in [(a,10,"x"),(a,20,"y"),(b,100,"private")]:store.create({"amount":n,"kind":k})
    q=Query(a)
    assert count(q)==2
    assert aggregate(q,"amount","sum")=={"count":2,"value":30}
    assert set(distinct(q,"kind"))=={"x","y"}
    with pytest.raises(ValueError):distinct(q,"kind",limit=1)
    with pytest.raises(ValueError):aggregate(q,"tenant","sum")
