import pytest
from pyweb.orm_pivot_difference import pivot_difference
def test_diff():
    r=pivot_difference([1,2],[2,3])
    assert r["attach"]=={3}
    assert r["detach"]=={1}
    assert r["keep"]=={2}
    assert pivot_difference([],[])["attach"]==set()
    with pytest.raises(ValueError): pivot_difference([None],[])
