import pytest
from pyweb.mongo_store import Documents
from pyweb.mongo_query import Query

@pytest.mark.parametrize("value",[2**63,-2**63-1])
def test_out_of_range_integer_rejected_before_storage(value):
    store=Documents(None,"tenant",fields=["amount"])
    with pytest.raises(ValueError,match="BSON range"):store.create({"amount":value})
    with pytest.raises(ValueError,match="BSON range"):Query(store).where("amount","eq",value)
    with pytest.raises(ValueError,match="BSON range"):store._public({"_id":"tenant:one","version":0,"amount":value})
