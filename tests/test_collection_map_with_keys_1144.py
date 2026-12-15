import pytest
from pyweb.collections import collect
def test_map_with_keys():
    c=collect([("a",1),("b",2),("a",3)])
    assert c.map_with_keys(lambda pair:{pair[0]:pair[1]})=={"a":3,"b":2}
    assert collect([]).map_with_keys(dict)=={}
    with pytest.raises(TypeError):c.map_with_keys(lambda pair:pair)
