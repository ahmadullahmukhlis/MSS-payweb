from unittest.mock import Mock
import pytest
from pyweb.mongo_store import Documents

def test_unset_is_tenant_scoped_and_versioned():
    collection=Mock()
    docs=Documents(collection,"shop",fields=["title","note"])
    collection.update_one.return_value.matched_count=1
    assert docs.unset("a",3,["note"])
    collection.update_one.assert_called_once_with({"tenant":"shop","_id":"shop:a","version":3},{"$unset":{"note":""},"$inc":{"version":1}})
    collection.update_one.return_value.matched_count=0
    assert not docs.unset("a",3,["note"])
    with pytest.raises(ValueError):docs.unset("a",3,["tenant"])
