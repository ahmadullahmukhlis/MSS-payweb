from unittest.mock import MagicMock
import pytest
from pyweb.mongo_store import Documents

def test_reverse_page_keeps_tenant_filter():
    c=MagicMock()
    c.find.return_value.sort.return_value.limit.return_value=[{"_id":"t:b","version":1},{"_id":"t:a","version":0}]
    d=Documents(c,"t",fields=["name"])
    assert d.page(after="c",limit=1,descending=True)=={"data":[{"id":"b","version":1}],"next_after":"b"}
    c.find.assert_called_once_with({"tenant":"t","_id":{"$lt":"t:c"}},d.projection)
    c.find.return_value.sort.assert_called_once_with("_id",-1)
    with pytest.raises(ValueError):d.page(descending=1)
