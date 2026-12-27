import pytest
from pyweb.scout_query_options import Filter,query_options

def query(operator,value):
    return query_options({"price"},set(),filters=[Filter("price",operator,value)])["filter"][0]

def test_in():
    assert query("IN",[1,2])=="price IN [1, 2]"

def test_not_in():
    assert query("NOT IN",["a","b"])=='price NOT IN ["a", "b"]'

@pytest.mark.parametrize("values",[[],list(range(51)),[1,1]])
def test_bad_membership(values):
    with pytest.raises(ValueError):query("IN",values)

def test_range():
    assert query("TO",[1,5])=="price 1 TO 5"

@pytest.mark.parametrize("values",[[5,1],[True,2],[1,float("inf")]])
def test_bad_range(values):
    with pytest.raises(ValueError):query("TO",values)
