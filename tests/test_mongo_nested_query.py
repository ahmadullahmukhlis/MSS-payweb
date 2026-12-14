import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.mongo_nested import NestedDocuments
from pyweb.mongo_nested_query import query_nested
class Info(BaseModel):
    model_config=ConfigDict(extra="forbid")
    kind:str
class Item(BaseModel):
    model_config=ConfigDict(extra="forbid")
    info:Info
def test_nested_queries_scope_and_reject_operators():
    mock=pytest.importorskip("mongomock")
    c=mock.MongoClient().db.records
    a=NestedDocuments(c,"a",Item);b=NestedDocuments(c,"b",Item)
    a.create({"info":{"kind":"x"}},identity="one")
    a.create({"info":{"kind":"y"}},identity="two")
    b.create({"info":{"kind":"x"}},identity="one")
    r=query_nested(a,{"info.kind":"x"},allowed={"info.kind":str})
    assert r["data"]==[{"id":"one","version":0,"document":{"info":{"kind":"x"}}}]
    with pytest.raises(ValueError):query_nested(a,{"info.kind":{"$ne":""}},allowed={"info.kind":str})
    with pytest.raises(ValueError):query_nested(a,{"tenant":"b"},allowed={"info.kind":str})
