import pytest
from types import SimpleNamespace
from pydantic import BaseModel,ConfigDict
from pyweb.mongo_store import Documents
from pyweb.mongo_nested import NestedDocuments
from pyweb.mongo_nested_pages import nested_page
from pyweb.mongo_nested_query import query_nested
from pyweb.mongo_bson_values import stored_version,json_document

def test_versions_and_node_budgets_without_optional_driver():
    assert stored_version(1)==1
    for value in (True,-1,2**53,"1"):
        with pytest.raises(ValueError):stored_version(value)
    with pytest.raises(ValueError):json_document([1,2],max_nodes=2)

def test_real_bson_roundtrip_flat_fields():
    bson=pytest.importorskip("bson")
    decoded=bson.BSON.encode({"_id":"a:one","version":2**32,"amount":2**40}).decode()
    assert type(decoded["version"]) is not int
    store=Documents(None,"a",fields=["amount"])
    result=store._public(decoded)
    assert result=={"id":"one","version":2**32,"amount":2**40}
    assert type(result["version"]) is int and type(result["amount"]) is int

class Payload(BaseModel):
    model_config=ConfigDict(extra="forbid")
    amounts:list[int]

class Cursor:
    def __init__(self,row):self.row=row
    def sort(self,*args):return self
    def limit(self,*args):return self
    def __iter__(self):return iter([self.row])

def test_real_bson_roundtrip_nested_reads():
    bson=pytest.importorskip("bson")
    row=bson.BSON.encode({"_id":"a:one","version":2**32,"document":{"amounts":[2**40]}}).decode()
    collection=SimpleNamespace(find_one=lambda *a:row,find=lambda *a:Cursor(row))
    store=NestedDocuments(collection,"a",Payload)
    expected={"id":"one","version":2**32,"document":{"amounts":[2**40]}}
    assert store.get("one")==expected
    assert nested_page(store)["data"]==[expected]
    assert query_nested(store,{},allowed={"amounts":int})["data"]==[expected]
    assert type(store.get("one")["version"]) is int

def test_nested_integer_bound():
    store=NestedDocuments(None,"a",Payload)
    with pytest.raises(ValueError):store._data({"amounts":[2**63]})
