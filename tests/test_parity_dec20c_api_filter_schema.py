import pytest
from pyweb.api_filter_schema import parse_filters

def test_required_filters():
    assert parse_filters({"id":"2"},{"id":int},required=["id"])=={"id":2}
    with pytest.raises(ValueError):
        parse_filters({},{"id":int},required=["id"])
    async def parser(value):return value
    with pytest.raises(TypeError):
        parse_filters({"id":"2"},{"id":parser})
