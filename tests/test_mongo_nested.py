import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.mongo_nested import NestedDocuments
class Line(BaseModel):
    model_config=ConfigDict(extra="forbid")
    qty:int
class Order(BaseModel):
    model_config=ConfigDict(extra="forbid")
    lines:list[Line]
def test_nested_replace_and_scope():
    mock=pytest.importorskip("mongomock")
    c=mock.MongoClient().db.orders
    a=NestedDocuments(c,"a",Order);b=NestedDocuments(c,"b",Order)
    a.create({"lines":[{"qty":1}]},identity="one")
    assert b.get("one") is None
    assert a.replace("one",0,{"lines":[{"qty":2}]})
    assert not a.replace("one",0,{"lines":[{"qty":3}]})
    assert a.get("one")["document"]["lines"][0]["qty"]==2
    with pytest.raises(ValueError):a.replace("one",1,{"lines":[{"$set":3}]})
