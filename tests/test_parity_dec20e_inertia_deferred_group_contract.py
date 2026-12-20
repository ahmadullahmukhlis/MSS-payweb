import pytest
from pyweb.inertia_deferred_group_contract import require_group_props

def test_required_props():
    groups={"data":{"items":lambda:[]}}
    assert "items" in require_group_props(groups,["items"])
    with pytest.raises(ValueError):require_group_props(groups,["unknown"])
    with pytest.raises(ValueError):require_group_props(groups,"items")
