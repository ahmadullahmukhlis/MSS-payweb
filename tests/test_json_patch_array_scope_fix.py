import pytest
from pyweb.json_serialization import restricted_json_patch

@pytest.mark.parametrize("op",[
    {"op":"add","path":"/a/0","value":9},
    {"op":"remove","path":"/a/0"},
])
def test_array_sibling_protection(op):
    with pytest.raises(PermissionError):
        restricted_json_patch({"a":[1,2]},[op],allowed_paths=["/a/0"])

def test_parent_scope():
    assert restricted_json_patch({"a":[1,2]},[{"op":"remove","path":"/a/0"}],allowed_paths=["/a"])=={"a":[2]}

def test_replace_index():
    assert restricted_json_patch({"a":[1,2]},[{"op":"replace","path":"/a/0","value":3}],allowed_paths=["/a/0"])=={"a":[3,2]}
