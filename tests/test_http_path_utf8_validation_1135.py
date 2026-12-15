import pytest
from pyweb.http_client import _path
@pytest.mark.parametrize("path",["/bad%","/bad%GG","/bad%FF","/bad%C0%AF"])
def test_invalid_path_encoding(path):
    with pytest.raises(ValueError):_path(path)
def test_valid_unicode_path():
    assert _path("/caf%C3%A9")=="/caf%C3%A9"
