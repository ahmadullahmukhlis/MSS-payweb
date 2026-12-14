import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.mongo_nested import NestedDocuments
class Item(BaseModel):
    model_config=ConfigDict(extra="forbid")
    name:str
def test_point_reads_validate_persisted_version():
    mock=pytest.importorskip("mongomock")
    c=mock.MongoClient().db.items
    a=NestedDocuments(c,"a",Item)
    a.create({"name":"demo"},identity="one")
    for version in (True,-1,"1",2**53):
        c.update_one({"_id":"a:one"},{"$set":{"version":version}})
        with pytest.raises(ValueError,match="Invalid stored version"):a.get("one")
    c.update_one({"_id":"a:one"},{"$set":{"version":2}})
    assert a.get("one")["version"]==2
    assert NestedDocuments(c,"b",Item).get("one") is None
