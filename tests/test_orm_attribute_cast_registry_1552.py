import pytest
from pyweb.orm_attribute_cast_registry import CastRegistry
def test_casts():
    c=CastRegistry({"age":int})
    assert c.cast({"age":"12"})=={"age":12}
    assert c.cast({"age":None})=={"age":None}
    assert c.cast({"name":"A"})=={"name":"A"}
    assert c.fields()==("age",)
    with pytest.raises(ValueError): c.cast({"age":"bad"})
