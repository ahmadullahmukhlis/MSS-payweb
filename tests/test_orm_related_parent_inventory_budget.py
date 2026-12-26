from itertools import repeat
import pytest
from pyweb.orm_relationship_group_loader import group_related

def test_bounded_parents_and_isolation():
    with pytest.raises(ValueError):group_related([],repeat(1),foreign_key="owner",max_parents=2)
    with pytest.raises(ValueError):group_related([],"owner",foreign_key="owner")
    source={"owner":1,"attrs":{"value":1}}
    result=group_related([source],[1,2],foreign_key="owner")
    result[1][0]["attrs"]["value"]=9
    assert source["attrs"]["value"]==1 and result[2]==()
