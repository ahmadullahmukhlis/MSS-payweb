from unittest.mock import Mock
import pytest
from pyweb.mongo_store import Documents

def test_get_many_order_and_scope():
    c=Mock()
    c.find.return_value=[{"_id":"a:b","version":0,"name":"B"},{"_id":"a:a","version":1,"name":"A"}]
    docs=Documents(c,"a",fields=["name"])
    assert [x["id"] for x in docs.get_many(["a","missing","b"])]==["a","b"]
    c.find.assert_called_once_with({"tenant":"a","_id":{"$in":["a:a","a:missing","a:b"]}},docs.projection)
    with pytest.raises(ValueError):docs.get_many(["a","a"])
    assert docs.get_many([])==[]
