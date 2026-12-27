import pytest
from pyweb.attribute_casts import record_cast, integer, trimmed_string

def test_record_cast():
    assert record_cast({"id":"12","name":" x "},{"id":integer,"name":trimmed_string},required=["id"]) == {"id":12,"name":"x"}
    assert record_cast({"extra":1},{},reject_unknown=False) == {}
    with pytest.raises(ValueError):
        record_cast({},{"id":integer},required=["id"])
    with pytest.raises(ValueError):
        record_cast({"extra":1},{})
