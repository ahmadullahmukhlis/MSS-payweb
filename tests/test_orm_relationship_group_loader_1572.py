import pytest
from pyweb.orm_relationship_group_loader import group_related
def test_grouping():
    rows=[{"pid":1,"id":2},{"pid":1,"id":3},{"pid":9,"id":4}]
    g=group_related(rows,[1,2],foreign_key="pid")
    assert len(g[1])==2
    assert g[2]==()
    assert 9 not in g
    assert group_related([],[],foreign_key="pid")=={}
    with pytest.raises(ValueError): group_related([{}],[1],foreign_key="pid")
    with pytest.raises(ValueError): group_related(rows,[1],foreign_key="pid",maximum=1)
