import pytest
from pyweb.api_sparse_fieldsets import parse_fields,sparse_resource
def test_fields():
    assert parse_fields("",{"id"})==()
    assert parse_fields("id, name",{"id","name"})==("id","name")
    assert sparse_resource({"id":1,"secret":"x"},("id",))=={"id":1}
    with pytest.raises(ValueError): parse_fields("secret",{"id"})
    with pytest.raises(ValueError): parse_fields("id,id",{"id"})
