from unittest.mock import MagicMock
import pytest
from pyweb.mongo_store import Documents

def test_page_presence_preserves_scope():
    c=MagicMock()
    c.find.return_value.sort.return_value.limit.return_value=[]
    d=Documents(c,"t",fields=["name"])
    assert d.page(after="a",filters={"name":None},present_fields=["name"])=={"data":[],"next_after":None}
    c.find.assert_called_once_with({"$and":[{"tenant":"t","name":None,"_id":{"$gt":"t:a"}},{"name":{"$exists":True}}]},d.projection)
    with pytest.raises(ValueError):d.page(present_fields=["tenant"])
