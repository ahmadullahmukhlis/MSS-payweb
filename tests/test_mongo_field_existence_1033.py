from unittest.mock import Mock
import pytest
from pyweb.mongo_store import Documents

def test_presence_count_keeps_equality_and_scope():
    c=Mock();c.count_documents.return_value=4
    d=Documents(c,"t",fields=["name"])
    assert d.count(filters={"name":None},present_fields=["name"])==4
    c.count_documents.assert_called_once_with({"$and":[{"tenant":"t","name":None},{"name":{"$exists":True}}]})
    with pytest.raises(ValueError):d.count(present_fields=["tenant"])
