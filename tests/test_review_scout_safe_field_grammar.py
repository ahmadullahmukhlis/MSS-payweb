import pytest
from pyweb.scout_query_options import Filter,Sort,query_options

def test_unsafe_configured_field():
    field="price OR active"
    with pytest.raises(ValueError):query_options({field},set(),filters=[Filter(field,"=",1)])
    with pytest.raises(ValueError):query_options(set(),{field},sort=[Sort(field)])
