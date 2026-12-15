import pytest
from pyweb.collections import collect

def test_field_projection_does_not_modify_input():
    rows=[{"id":1,"private":"hidden"},{"id":2,"name":None}]
    c=collect(rows)
    assert c.only_fields(["name","id"]).all()==[{"id":1},{"name":None,"id":2}]
    assert c.except_fields(["private"]).all()==[{"id":1},{"id":2,"name":None}]
    assert rows[0]["private"]=="hidden"
    with pytest.raises(TypeError):collect([1]).only_fields(["id"])
    with pytest.raises(ValueError):c.except_fields("id")
