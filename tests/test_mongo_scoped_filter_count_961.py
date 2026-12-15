from unittest.mock import Mock
import pytest
from pyweb.mongo_store import Documents

def test_count_filters_cannot_override_tenant():
    collection=Mock();collection.count_documents.return_value=2
    docs=Documents(collection,"store",fields=["status"])
    assert docs.count(filters={"status":"active"})==2
    collection.count_documents.assert_called_once_with({"tenant":"store","status":"active"})
    with pytest.raises(ValueError):docs.count(filters={"tenant":"other"})
    with pytest.raises(ValueError):docs.count(filters={"status":{"$ne":"active"}})
    assert collection.count_documents.call_count==1
