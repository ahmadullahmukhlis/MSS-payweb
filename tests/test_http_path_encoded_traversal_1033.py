import pytest
from pyweb.http_client import _path

@pytest.mark.parametrize("value",["/a/%2e%2e/b","/a/%2Fsecret","/a/%5csecret","/a/%252e%252e","/a/%00","/a/%3f","/a/.."])
def test_ambiguous_paths_rejected(value):
    with pytest.raises(ValueError):_path(value)

def test_safe_encoded_path():
    assert _path("/items/caf%C3%A9")=="/items/caf%C3%A9"
