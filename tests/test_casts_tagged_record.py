import pytest
from pyweb.attribute_casts import tagged_record_cast, integer

def test_tagged():
    assert tagged_record_cast({"type":"id","value":"2"},"type",{"id":{"value":integer}})=={"type":"id","value":2}

@pytest.mark.parametrize("value",[{},{"type":"unknown"},{"type":"id"},{"type":"id","value":1,"extra":2}])
def test_invalid(value):
    with pytest.raises(ValueError):
        tagged_record_cast(value,"type",{"id":{"value":integer}})
