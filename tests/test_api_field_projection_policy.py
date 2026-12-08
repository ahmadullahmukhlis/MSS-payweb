import pytest
from pyweb.api_field_projection_policy import project

def test_projection():
    row={"id":1,"name":"a","password":"hidden"}
    assert project(row,["name"],allowed={"id","name"},required=["id"])=={"id":1,"name":"a"}
    with pytest.raises(ValueError):project(row,["password"],allowed={"id"})
