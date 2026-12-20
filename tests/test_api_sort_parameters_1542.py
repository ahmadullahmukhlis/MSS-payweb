import pytest
from pyweb.api_sort_parameters import parse_sort,SortField
def test_sort():
    assert parse_sort("",{"id"})==()
    assert parse_sort("-name,id",{"name","id"})==(SortField("name",True),SortField("id"))
    with pytest.raises(ValueError): parse_sort("secret",{"id"})
    with pytest.raises(ValueError): parse_sort("id,-id",{"id"})
    with pytest.raises(ValueError): parse_sort("id,name",{"id","name"},maximum=1)
