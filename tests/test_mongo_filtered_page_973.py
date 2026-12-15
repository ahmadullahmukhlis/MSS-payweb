from unittest.mock import MagicMock
import pytest
from pyweb.mongo_store import Documents

def test_filtered_page_preserves_tenant_and_cursor():
    collection=MagicMock()
    collection.find.return_value.sort.return_value.limit.return_value=[]
    docs=Documents(collection,"tenant",fields=["status"])
    assert docs.page(after="a",filters={"status":"open"})=={"data":[],"next_after":None}
    assert collection.find.call_args.args[0]=={"tenant":"tenant","status":"open","_id":{"$gt":"tenant:a"}}
    with pytest.raises(ValueError):docs.page(filters={"tenant":"other"})
    with pytest.raises(ValueError):docs.page(filters={"status":{"$ne":"open"}})
