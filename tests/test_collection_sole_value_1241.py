import pytest
from pyweb.collections import collect

def test_sole_value_projection():
    values=collect([{"id":1,"name":"A"},{"id":2,"name":"B"}])
    assert values.sole_value("name",lambda item:item["id"]==2)=="B"
    with pytest.raises(Exception):values.sole_value("name")
    with pytest.raises(Exception):values.sole_value("name",lambda item:False)
