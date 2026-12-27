import pytest
from pyweb.inertia_deferred_group_contract import select_groups, select_props, add_deferred_prop, move_deferred_prop, rename_deferred_group

@pytest.mark.parametrize("select", [select_groups, select_props])
@pytest.mark.parametrize("names", [[[]], [None], ["__proto__"], ["x"]*1001])
def test_invalid_selection(select, names):
    with pytest.raises(ValueError):
        select({"main": {"items": lambda: []}}, names)

def test_invalid_mutations():
    groups = {"main": {"items": lambda: []}}
    with pytest.raises(ValueError):
        add_deferred_prop(groups, [], "new", lambda: 1)
    with pytest.raises(ValueError):
        move_deferred_prop(groups, "items", [])
    with pytest.raises(ValueError):
        rename_deferred_group(groups, "main", [])
    assert list(select_props(groups, ["items"])["main"]) == ["items"]
