import pytest
from pyweb.api_filter_schema import parse_filters
def test_filters():
    assert parse_filters({},{"id":int})=={}
    assert parse_filters({"id":"42"},{"id":int})=={"id":42}
    assert parse_filters({"name":"A"},{"name":str.lower})=={"name":"a"}
    with pytest.raises(ValueError): parse_filters({"secret":"x"},{"id":int})
    with pytest.raises(ValueError): parse_filters({"id":"x"},{"id":int})
    with pytest.raises(ValueError): parse_filters({"a":"1","b":"2"},{"a":int,"b":int},maximum=1)
