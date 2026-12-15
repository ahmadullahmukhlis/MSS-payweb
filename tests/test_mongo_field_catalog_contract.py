import pytest
from pyweb.mongo_store import Documents

@pytest.mark.parametrize("fields",["abc",{"name":1},["name","name"],["name",1]])
def test_invalid_field_catalog(fields):
    with pytest.raises(ValueError):
        Documents(None,"tenant",fields=fields)

def test_valid_field_catalog():
    assert Documents(None,"tenant",fields=["name"]).fields=={"name"}
