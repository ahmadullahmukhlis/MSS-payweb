import pytest
from pyweb.api_resource_includes import include_tree

def test_nested_includes():
    assert include_tree(["user.profile","user.roles"])=={"user":{"profile":{},"roles":{}}}
    with pytest.raises(ValueError):include_tree(["user..roles"])
    with pytest.raises(ValueError):include_tree(["a.b.c"],max_depth=2)
