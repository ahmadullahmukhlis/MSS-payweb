import pytest
from pyweb.api_sort_parameters import parse_sort,SortField

def test_default_sort():
    assert parse_sort("",{"id","name"},default="-id")== (SortField("id",True),)
    assert parse_sort("name",{"id","name"},default="-id")== (SortField("name"),)
    with pytest.raises(ValueError):
        parse_sort("",{"id"},default="unknown")
    with pytest.raises(ValueError):
        parse_sort("id,"*5000,{"id"})
