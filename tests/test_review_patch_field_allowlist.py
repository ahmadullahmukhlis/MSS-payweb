import pytest
from pyweb.request_input import patch_input_restrict

@pytest.mark.parametrize("allowed",["name",None,{"name":True},[[]]])
def test_invalid_allowlist(allowed):
    with pytest.raises(ValueError):
        patch_input_restrict({"name":"a"},{"name":{"type":str}},allowed)

def test_explicit_allowlist():
    assert patch_input_restrict({"name":"a"},{"name":{"type":str}},["name"])=={"name":"a"}
