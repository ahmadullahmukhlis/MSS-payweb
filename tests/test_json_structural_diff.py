import pytest
from pyweb.json_serialization import structural_diff

def test_structural_diff():
    assert structural_diff({"a/b":[1,2],"old":None},{"a/b":[True,2,3],"new":None}) == {
        "/a~1b/0":"modified","/a~1b/2":"added","/old":"removed","/new":"added"}
    assert structural_diff({"a":1},{"a":1}) == {}
    assert structural_diff(None,[]) == {"":"modified"}

def test_budget():
    with pytest.raises(ValueError):
        structural_diff([1,2],[1,2],maximum=2)
