from unittest.mock import Mock
import pytest
from pyweb.mongo_store import Documents

def test_create_many_validates_before_insert():
    c=Mock();docs=Documents(c,"a",fields=["name"])
    ids=docs.create_many([{"name":"A"},{"name":"B"}])
    rows=c.insert_many.call_args.args[0]
    assert rows==[{"tenant":"a","_id":"a:"+identity,"version":0,"name":name} for identity,name in zip(ids,["A","B"])]
    assert c.insert_many.call_args.kwargs=={"ordered":True}
    with pytest.raises(ValueError):docs.create_many([{"name":"A"},{"tenant":"b"}])
    assert c.insert_many.call_count==1
