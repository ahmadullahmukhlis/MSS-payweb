from unittest.mock import Mock
from pyweb.mongo_store import Documents

def test_count_is_tenant_scoped():
    collection=Mock()
    collection.count_documents.return_value=3
    docs=Documents(collection,"tenant-a",fields=["title"])
    assert docs.count()==3
    collection.count_documents.assert_called_once_with({"tenant":"tenant-a"})
