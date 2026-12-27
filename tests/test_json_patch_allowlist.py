import pytest
from pyweb.json_serialization import restricted_json_patch

def test_allowed_patch():
    assert restricted_json_patch({"a":{"b":1},"secret":2},[{"op":"replace","path":"/a/b","value":3}],allowed_paths=["/a"])=={"a":{"b":3},"secret":2}

@pytest.mark.parametrize("operation",[
    {"op":"replace","path":"/ab","value":1},
    {"op":"copy","from":"/secret","path":"/a"},
    {"op":"move","from":"/secret","path":"/a"},
    {"op":"replace","path":"","value":{}},
])
def test_denied_patch(operation):
    with pytest.raises(PermissionError):
        restricted_json_patch({"a":0,"ab":1,"secret":2},[operation],allowed_paths=["/a"])
