import pytest
from pyweb.model_lifecycle import _allowed_fields

@pytest.mark.parametrize("value",[None,{"name":True},42])
def test_invalid_allowlist(value):
    with pytest.raises(ValueError):_allowed_fields(value)

def test_valid_allowlist():
    assert _allowed_fields(iter(["name"]))==frozenset({"name"})
