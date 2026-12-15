import pytest
from pyweb.collections import collect

def test_map_to_groups():
    grouped=collect([("a",1),("b",2),("a",3)]).map_to_groups(lambda pair:{pair[0]:pair[1]})
    assert list(grouped)==["a","b"]
    assert grouped["a"].all()==[1,3]
    assert grouped["b"].all()==[2]
    with pytest.raises(TypeError):collect([1]).map_to_groups(lambda v:v)
