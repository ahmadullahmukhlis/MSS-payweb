import pytest
from pyweb.orm_pivot_difference import pivot_add_plan,pivot_remove_plan,pivot_toggle_plan

@pytest.mark.parametrize("operation",[pivot_add_plan,pivot_remove_plan,pivot_toggle_plan])
def test_invalid_identities(operation):
    for current,requested in [("abc",[]),([],"abc"),([1],[None]),([None],[])]:
        with pytest.raises(ValueError):operation(current,requested)

def test_plans():
    assert pivot_add_plan([1],[2])["attach"]==(2,)
    assert pivot_remove_plan([1,2],[1])["detach"]==(1,)
    assert pivot_toggle_plan([1,2],[1,3])=={"attach":(3,),"detach":(1,),"keep":(2,)}
