from unittest.mock import Mock
import pytest
from pyweb.mongo_store import Documents

def test_exists_is_scoped_and_projected():
    collection=Mock()
    docs=Documents(collection,"tenant",fields=["title"])
    collection.find_one.return_value={"_id":"tenant:a"}
    assert docs.exists("a") is True
    collection.find_one.assert_called_once_with({"tenant":"tenant","_id":"tenant:a"},{"_id":1})
    collection.find_one.return_value=None
    assert docs.exists("b") is False
    with pytest.raises(ValueError):docs.exists("../b")
