import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.mongo_nested import NestedDocuments
from pyweb.mongo_nested_query import query_nested
class Doc(BaseModel):
    model_config=ConfigDict(extra="forbid")
    name:str

def test_nested_query_rejects_invalid_versions():
    mongo=pytest.importorskip("mongomock")
    collection=mongo.MongoClient().db.documents
    store=NestedDocuments(collection,"tenant",Doc)
    store.create({"name":"example"},identity="one")
    for version in (True,-1,"1",2**53):
        collection.update_one({"_id":"tenant:one"},{"$set":{"version":version}})
        with pytest.raises(ValueError,match="Invalid stored version"):
            query_nested(store,{"name":"example"},allowed={"name":str})
    collection.update_one({"_id":"tenant:one"},{"$set":{"version":1}})
    assert query_nested(store,{},allowed={"name":str})["data"][0]["version"]==1
