import pytest
from pyweb.api_sparse_fieldsets import parse_fields,sparse_resource

def test_defaults_and_strict_projection():
    assert parse_fields("",{"id","name"},default="id")==("id",)
    assert sparse_resource({"id":1},["id"],strict=True)=={"id":1}
    with pytest.raises(ValueError):
        sparse_resource({"id":1},["name"],strict=True)
