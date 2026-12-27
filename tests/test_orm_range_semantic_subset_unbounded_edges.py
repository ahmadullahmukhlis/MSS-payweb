import pytest
from pyweb.orm_query_range_filters import range_require_subset

def test_unbounded_edge_flags():
    requested={"lower":None,"upper":5,"inclusive_lower":False}
    assert range_require_subset(requested,{"lower":None,"upper":10})["upper"]==5
    with pytest.raises(PermissionError):range_require_subset({"lower":None,"upper":5},{"lower":0,"upper":10})
    with pytest.raises(PermissionError):range_require_subset({"lower":0,"upper":5},{"lower":0,"upper":5,"inclusive_upper":False})
