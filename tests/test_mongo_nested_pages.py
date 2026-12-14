import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.mongo_nested import NestedDocuments
from pyweb.mongo_nested_pages import nested_page
class Item(BaseModel):
    model_config=ConfigDict(extra="forbid")
    value:int
def test_nested_pages_are_tenant_scoped():
    mock=pytest.importorskip("mongomock")
    collection=mock.MongoClient().db.rows
    a=NestedDocuments(collection,"a",Item);b=NestedDocuments(collection,"b",Item)
    for identity,value in [("one",1),("two",2)]:a.create({"value":value},identity=identity)
    b.create({"value":99},identity="one")
    page=nested_page(a,limit=1)
    assert page=={"data":[{"id":"one","version":0,"document":{"value":1}}],"next_after":"one"}
    assert nested_page(a,after="one")["data"][0]["document"]=={"value":2}
    with pytest.raises(ValueError):nested_page(a,after="$bad")
